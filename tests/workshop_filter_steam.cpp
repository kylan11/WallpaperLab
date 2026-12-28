// Simulate Steam returning restricted items even when exclusions were requested.
#include "steam_abi.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
using namespace studio::steamabi;
namespace {
constexpr uint64_t first=10000000;
constexpr const char* ratings[]={"Everyone","Questionable","Mature","Sensitive","Nudity",
                                "Sexual Content","sEnSiTiVe CoNtEnT","Everyone","","Mature Content"};
unsigned row(uint64_t h,unsigned i){return h>=first?unsigned(h-first):i;}
void record(const char* operation,const char* value){
 std::ofstream(std::getenv("STUDIO_TEST_CALLS"),std::ios::app)<<operation<<" "<<value<<"\n";
}
}
extern "C" {
int SteamAPI_InitFlat(char*){return 0;}
void SteamAPI_Shutdown(){}
void* SteamAPI_SteamApps_v008(){return (void*)ratings;}
void* SteamAPI_SteamUGC_v020(){return (void*)ratings;}
void* SteamAPI_SteamFriends_v017(){return (void*)ratings;}
bool SteamAPI_ISteamApps_BIsSubscribedApp(void*,uint32_t){return true;}
int SteamAPI_GetHSteamPipe(){return 1;}
void SteamAPI_ManualDispatch_Init(){}
void SteamAPI_ManualDispatch_RunFrame(int){}
bool SteamAPI_ManualDispatch_GetNextCallback(int,Callback*){return false;}
bool SteamAPI_ManualDispatch_GetAPICallResult(int,uint64_t h,void* data,int,int,bool*){
 auto& r=*static_cast<QueryResult*>(data);r.result=1;r.total=r.returned=h>=first?1:std::size(ratings);return true;
}
bool SteamAPI_ISteamFriends_RequestUserInformation(void*,uint64_t,bool){return true;}
const char* SteamAPI_ISteamFriends_GetFriendPersonaName(void*,uint64_t){return "Fixture";}
#define UGC(name) SteamAPI_ISteamUGC_##name
uint64_t UGC(CreateQueryAllUGCRequestCursor)(void*,int,int,uint32_t,uint32_t,const char*){return 1;}
uint64_t UGC(CreateQueryUserUGCRequest)(void*,uint32_t,int,int,int,uint32_t,uint32_t,uint32_t){return 1;}
uint64_t UGC(CreateQueryUGCDetailsRequest)(void*,uint64_t* id,uint32_t){return *id;}
bool UGC(SetReturnLongDescription)(void*,uint64_t,bool){return true;}
bool UGC(SetReturnMetadata)(void*,uint64_t,bool){return true;}
bool UGC(SetReturnChildren)(void*,uint64_t,bool){return true;}
bool UGC(SetMatchAnyTag)(void*,uint64_t,bool){return true;}
bool UGC(SetRankedByTrendDays)(void*,uint64_t,uint32_t){return true;}
bool UGC(AddRequiredTag)(void*,uint64_t,const char*){return true;}
bool UGC(AddExcludedTag)(void*,uint64_t,const char* tag){record("exclude",tag);return true;}
uint64_t UGC(SendQueryUGCRequest)(void*,uint64_t h){return h;}
bool UGC(ReleaseQueryUGCRequest)(void*,uint64_t){return true;}
bool UGC(GetQueryUGCResult)(void*,uint64_t h,uint32_t i,Details* d){
 auto n=row(h,i);if(n>=std::size(ratings))return false;
 if(n==0&&std::getenv("STUDIO_TEST_DEPENDENCY"))d->children=1;
 d->id=first+n;d->owner=76561198000000000ull;d->consumerApp=431960;d->result=1;
 std::snprintf(d->title,sizeof(d->title),"Fixture %u",n);return true;
}
bool UGC(GetQueryUGCChildren)(void*,uint64_t,uint32_t,uint64_t* out,uint32_t size){
 if(!size)return false;
 record("dependency","restricted");*out=first+2;return true;
}
uint32_t UGC(GetQueryUGCNumTags)(void*,uint64_t,uint32_t){return 2;}
bool UGC(GetQueryUGCTag)(void*,uint64_t h,uint32_t i,uint32_t n,char* out,uint32_t size){
 std::snprintf(out,size,"%s",n?ratings[row(h,i)]:(row(h,i)==6?"Everyone":"Scene"));return true;
}
uint32_t UGC(GetQueryUGCContentDescriptors)(void*,uint64_t h,uint32_t i,int* out,uint32_t size){
 if(row(h,i)!=7||!size)return 0;
 *out=3;return 1;
}
bool UGC(GetQueryUGCPreviewURL)(void*,uint64_t h,uint32_t i,char*,uint32_t){
 record("preview",std::to_string(row(h,i)).c_str());return false;
}
bool UGC(GetQueryUGCMetadata)(void*,uint64_t,uint32_t,char*,uint32_t){return false;}
bool UGC(GetQueryUGCStatistic)(void*,uint64_t,uint32_t,int,uint64_t*){return false;}
bool UGC(GetItemInstallInfo)(void*,uint64_t,uint64_t*,char*,uint32_t,uint32_t*){return false;}
uint64_t UGC(SubscribeItem)(void*,uint64_t){record("subscribe","attempted");return 0;}
}
