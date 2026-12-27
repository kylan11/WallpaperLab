#include "WallpaperEngine/Logging/Log.h"
#include "WallpaperEngine/Render/Shaders/ShaderUnit.h"
#include <iostream>
#include <memory>
#include <string>

using namespace WallpaperEngine::Render::Shaders;

static bool checkParticle(const ComboMap& material, const ComboMap& overrides, bool enabled) {
    auto files = std::make_unique<WallpaperEngine::FileSystem::Container>();
    files->getVFS().add("shaders/depth.h", R"(
float sampleDepth() { return texture(SOFTBLEND_DEPTH_SAMPLER, vec2(0.5)).r; }
)");
    files->getVFS().add("shaders/common_softblending.h", R"(
#include "depth.h"
float opacity() { return sampleDepth(); }
)");
    AssetLocator assets(std::move(files));
    const ShaderConstantMap constants;
    const TextureMap textures;
    ShaderUnit particle(GLSLContext::UnitType_Fragment, "particle", R"(
// [COMBO] {"combo":"SOFTBLENDING","default":0}
#if SOFTBLENDING
#define SOFTBLEND_DEPTH_SAMPLER g_Texture2
uniform sampler2D g_Texture2; // {"default":"_rt_FullDepthBuffer"}
#include "common_softblending.h"
#endif
uniform sampler2D g_Texture0; // {"default":"base"}
uniform vec3 tint;
void main() {
#if SOFTBLENDING
    gl_FragColor = vec4(tint, opacity());
#else
    gl_FragColor = vec4(tint, 1.0);
#endif
}
)", assets, constants, textures, textures, material, overrides);
    const auto [vertex, fragment] = GLSLContext::get().toGlsl(
        "#version 330\nvoid main() { gl_Position = vec4(0,0,0,1); }", particle.compile());
    // GLSLContext appends the original source in a disabled block.
    const auto active = fragment.substr(0, fragment.find("#if 0"));
    return !vertex.empty() && !active.empty() && (active.find("g_Texture2") != std::string::npos) == enabled
        && particle.getTextures().contains(2) == enabled && particle.getTextures().contains(0);
}

int main() {
    sLog.addError(&std::cerr);
    const ComboMap on{{"SOFTBLENDING", 1}}, off{{"SOFTBLENDING", 0}};
    if (!checkParticle({}, {}, false) || !checkParticle(on, {}, true)
        || !checkParticle(off, on, true) || !checkParticle(on, off, false)) {
        std::cerr << "Particle shader failed to compile or used the wrong depth sampler branch\n";
        return 1;
    }
}
