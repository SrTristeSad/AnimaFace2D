#include "../face_api.h"
#include <cassert>
#include <iostream>
#include <array>
#include <vector>
#include <fstream>
#include <cmath>
#include <cstring>
int main(int argc,char** argv) {
 assert(argc==2);
 std::ifstream f(argv[1]);std::array<double,68> v{},d{};
 for(auto& x:v)f>>x;
 std::array<int32_t,174> t{};for(auto& x:t)f>>x;assert(f.good()||f.eof());
 assert(af_version()==1);
 double pose[9]={.8,.6,.2,.3,.5,.4,-.2,.3,.1};
 assert(af_deform(v.data(),68,t.data(),174,pose,9,1.,1.,d.data(),68));
 assert(d!=v);
 constexpr int width=96,height=80;
 std::vector<uint8_t> src(width*height*4),out(src.size());
 for(int i=0;i<width*height;++i){src[i*4]=i%255;src[i*4+1]=(i/width)*3;src[i*4+2]=120;src[i*4+3]=255;}
 assert(af_warp(src.data(),src.size(),v.data(),d.data(),68,t.data(),174,width,height,out.data(),out.size()));
 assert(src!=out);
 auto stable=out;
 for(int i=0;i<1000;++i){assert(af_deform(v.data(),68,t.data(),174,pose,9,1.,1.,d.data(),68));assert(af_warp(src.data(),src.size(),v.data(),d.data(),68,t.data(),174,width,height,out.data(),out.size()));assert(stable==out);}
 assert(!af_deform(v.data(),67,t.data(),174,pose,9,1.,1.,d.data(),68));
 auto invalid=t;invalid[0]=-1;assert(!af_deform(v.data(),68,invalid.data(),174,pose,9,1.,1.,d.data(),68));
 assert(!af_warp(src.data(),src.size()-1,v.data(),d.data(),68,t.data(),174,width,height,out.data(),out.size()));
 const char* crc="123456789";assert(af_crc32(reinterpret_cast<const uint8_t*>(crc),9)==0xcbf43926u);
 const char* path="native-api-test.tmp";assert(af_file_save(path,src.data(),src.size()));
 uint64_t len=0;assert(af_file_size(path,&len)&&len==src.size());assert(af_file_read(path,out.data(),out.size())&&out==src);std::remove(path);
 std::cout<<"Standalone C++ API: 1000 deterministic frames, invalid inputs, CRC, atomic file save/read passed\n";
}
