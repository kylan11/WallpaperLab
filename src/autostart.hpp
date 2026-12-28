#pragma once
#include "preferences.hpp"
#include "session_cache.hpp"
#include <chrono>
#include <fstream>
#include <stdexcept>
#include <unistd.h>

namespace studio {
inline fs::path startupFile() {
    return configDir().parent_path()/"autostart/wallpaper-studio.desktop";
}

inline std::string startupEntry(bool legacy=false,bool previous=false) {
    const char* home = getenv("HOME");
    if (!home || !fs::path(home).is_absolute()) throw std::runtime_error("Invalid home directory");
    const auto launcher = (fs::path(home)/(previous?".local/bin/wallpaper-lab":".local/bin/wallpaper-studio")).string();
    const std::string name=previous?"Wallpaper Lab":"Wallpaper Studio";
    // Desktop Entry Exec escaping is separate from shell escaping. There is
    // no shell here and no project path, preference or token in the entry.
    std::string quoted, plain;
    for (unsigned char c : launcher) {
        if (c < 32) throw std::runtime_error("Unsupported launcher path");
        if (c == '\\') plain += '\\';
        plain += c;
        if (c == '%') quoted += '%';
        if (c == '"' || c == '$' || c == '`' || c == '\\') quoted += "\\\\";
        if (c == '\\') quoted += '\\';
        quoted += c;
    }
    // Match the complete historical opt-in, including the current user's launcher.
    // Extra keys (especially Hidden), other commands and symlinks are user-owned.
    if(legacy)return "[Desktop Entry]\nType=Application\nName="+name+" background\n"
                     "Exec=\"" + quoted + "\" --restore\nTerminal=false\nX-GNOME-Autostart-enabled=true\n";
    return "[Desktop Entry]\nType=Application\nName="+name+"\n"
           "Comment=Restore saved wallpapers without opening the library\n"
           "Terminal=false\nStartupNotify=false\n"
           "TryExec=" + plain + (previous?"\nX-Wallpaper-Lab":"\nX-Wallpaper-Studio")+"-Managed=true\nExec=\"" + quoted + "\" --session-start\n";
}

// Plain Hyprland starts its own target but may leave XDG autostart inactive.
// Request just our generated unit. UWSM and XDG can request the very same unit.
inline fs::path startupHook(){
    return configDir().parent_path()/"systemd/user/hyprland-session.target.d/50-wallpaper-studio.conf";
}
inline std::string startupHookEntry(){
    return "[Unit]\n# Managed by Wallpaper Studio\nWants=app-wallpaper\\x2dstudio@autostart.service\n";
}
inline bool managedStartupFile(const fs::path& file,const std::string& expected){
    if(!fs::is_regular_file(fs::symlink_status(file))||fs::file_size(file)!=expected.size())return false;
    std::ifstream input(file);
    return std::string(std::istreambuf_iterator<char>(input), {})==expected;
}
// Only adopt a previous opt-in when the installer linked its launcher to ours.
inline std::string previousStartupEntry(const fs::path& file){
    if(!fs::is_regular_file(fs::symlink_status(file)))return {};
    const char* home=getenv("HOME");
    if(!home)return {};
    const auto bin=fs::path(home)/".local/bin";
    std::error_code ec;
    if(!fs::is_symlink(bin/"wallpaper-lab")||!fs::equivalent(bin/"wallpaper-lab",bin/"wallpaper-studio",ec))return {};
    for(bool legacy:{false,true}){
        auto entry=startupEntry(legacy,true);
        if(managedStartupFile(file,entry))return entry;
    }
    return {};
}
inline bool startupEnabled(){
    try{return managedStartupFile(startupFile(),startupEntry())||
               !previousStartupEntry(startupFile().parent_path()/"wallpaper-lab.desktop").empty();}
    catch(const std::exception&){return false;}
}
inline void publishStartupFile(const fs::path& file,const std::string& content,bool migrate=false){
    fs::create_directories(file.parent_path());
    auto temp = file.string() + ".XXXXXX";
    int fd = mkstemp(temp.data());
    if (fd < 0) throw std::runtime_error("Cannot create autostart entry");
    const auto bytes = write(fd, content.data(), content.size());
    const bool complete = close(fd) == 0 && bytes == static_cast<ssize_t>(content.size());
    // New entries use no-clobber publication. Recheck the old content immediately
    // before replacing a backed-up legacy file with the completed new entry.
    const bool published = complete && (migrate ?
        managedStartupFile(file,startupEntry(true)) && rename(temp.c_str(),file.c_str())==0 :
        link(temp.c_str(),file.c_str())==0);
    unlink(temp.c_str());
    if (!published) throw std::runtime_error("Cannot publish autostart entry");
}

inline void setStartup(bool enable,bool repair=false) try {
    ControllerLock lock;
    auto file=startupFile(),hook=startupHook();
    const auto oldFile=file.parent_path()/"wallpaper-lab.desktop",oldHook=hook.parent_path()/"50-wallpaper-lab.conf";
    const auto oldEntry=previousStartupEntry(oldFile);
    const bool upgrade=!oldEntry.empty(),oldLinked=upgrade&&fs::exists(fs::symlink_status(oldHook));
    const std::string oldUnit="[Unit]\n# Managed by Wallpaper Lab\nWants=app-wallpaper\\x2dlab@autostart.service\n";
    const bool present=fs::exists(fs::symlink_status(file)),linked=fs::exists(fs::symlink_status(hook));
    const bool legacy=present&&managedStartupFile(file,startupEntry(true));
    const bool current=present&&managedStartupFile(file,startupEntry());
    if(repair&&!legacy&&!current&&!upgrade)return;
    if(present&&!legacy&&!current)
        throw std::runtime_error("An unrelated or edited autostart entry already exists" + std::string(": ")+file.string());
    if(linked&&!managedStartupFile(hook,startupHookEntry()))
        throw std::runtime_error("An unrelated or edited autostart entry already exists" + std::string(": ")+hook.string());
    if(oldLinked&&!managedStartupFile(oldHook,oldUnit))
        throw std::runtime_error("An unrelated or edited autostart entry already exists" + std::string(": ")+oldHook.string());
    if(!upgrade&&!legacy&&enable==present&&enable==linked)return;
    if(enable){
        auto launcher=fs::path(getenv("HOME"))/".local/bin/wallpaper-studio";
        if(!fs::is_regular_file(launcher)||access(launcher.c_str(),X_OK))
            throw std::runtime_error("Install the Wallpaper Studio launcher before enabling autostart");
    }
    if(present||linked||upgrade){
        auto backup=stateDir()/"backups"/("autostart-"+std::to_string(std::chrono::system_clock::now().time_since_epoch().count()));
        fs::create_directories(backup);
        if(present)fs::copy_file(file,backup/file.filename());
        if(linked)fs::copy_file(hook,backup/hook.filename());
        if(upgrade)fs::copy_file(oldFile,backup/oldFile.filename());
        if(oldLinked)fs::copy_file(oldHook,backup/oldHook.filename());
    }
    if(enable){
        if(!linked)publishStartupFile(hook,startupHookEntry());
        try{if(!present||legacy)publishStartupFile(file,startupEntry(),legacy);}
        catch(...){
            if(!linked&&managedStartupFile(hook,startupHookEntry()))fs::remove(hook);
            throw;
        }
    }else{
        if(present)fs::remove(file);
        try{if(linked)fs::remove(hook);}
        catch(...){if(present)publishStartupFile(file,startupEntry(legacy));throw;}
    }
    if(upgrade)try{
        if(!managedStartupFile(oldFile,oldEntry)||(oldLinked&&!managedStartupFile(oldHook,oldUnit)))
            throw std::runtime_error("An unrelated or edited autostart entry already exists");
        fs::remove(oldFile);
        try{if(oldLinked)fs::remove(oldHook);}
        catch(...){publishStartupFile(oldFile,oldEntry);throw;}
    }catch(...){
        if(enable){
            if(!present&&managedStartupFile(file,startupEntry()))fs::remove(file);
            if(!linked&&managedStartupFile(hook,startupHookEntry()))fs::remove(hook);
        }else{
            if(present)publishStartupFile(file,startupEntry(legacy));
            if(linked)publishStartupFile(hook,startupHookEntry());
        }
        throw;
    }
    if(!enable)clearSessionFrames();
}catch(const fs::filesystem_error& e){
    throw std::runtime_error(std::string("Cannot publish autostart entry")+": "+e.what());
}
}
