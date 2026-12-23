// Filesystem bridge for Unicode Windows paths and atomic writes; no runtime Python.
#include "face_api.h"
#include <filesystem>
#include <fstream>
#include <random>
#include <system_error>
#include <cstring>
#include <string>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <commdlg.h>
#else
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#endif
namespace fs=std::filesystem;
namespace {
constexpr uint64_t max_bytes=640ull*1024*1024;
}
extern "C" {
int af_file_size(const char* path,uint64_t* size) {
    try {
        if(!path||!size)return 0;
        auto p=fs::u8path(path);if(!fs::is_regular_file(p))return 0;
        auto n=fs::file_size(p);if(n>max_bytes)return 0;
        *size=n;return 1;
    } catch(...) {return 0;}
}
int af_file_read(const char* path,uint8_t* bytes,size_t size) {
    try {
        uint64_t n=0;
        if(!bytes||!af_file_size(path,&n)||n!=size)return 0;
        std::ifstream f(fs::u8path(path),std::ios::binary);
        return f.read(reinterpret_cast<char*>(bytes),static_cast<std::streamsize>(size))&&f.peek()==std::ifstream::traits_type::eof();
    }catch(...){return 0;}
}
int af_file_save(const char* path,const uint8_t* bytes,size_t size) {
    fs::path temp;
    try {
        if(!path||!bytes||size>max_bytes)return 0;
        auto p=fs::u8path(path);
        std::random_device random;
        // Unique same-directory temporary. Never replace the existing project unless the write succeeds.
        for(int i=0;i<20;++i){
            temp=p;temp+=(".tmp-"+std::to_string(random())+"-"+std::to_string(random()));
            if(!fs::exists(temp))break;temp.clear();
        }
        if(temp.empty())return 0;
#ifdef _WIN32
        HANDLE handle=CreateFileW(temp.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(handle==INVALID_HANDLE_VALUE)return 0;
        DWORD written=0;
        bool ok=WriteFile(handle,bytes,static_cast<DWORD>(size),&written,nullptr)&&written==size&&FlushFileBuffers(handle);
        CloseHandle(handle);
        if(ok&&MoveFileExW(temp.c_str(),p.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))return 1;
#else
        // The rename is atomic on a single filesystem. Use exclusive open to avoid following a symlink.
        int fd=::open(temp.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
        if(fd<0)return 0;
        size_t pos=0;
        while(pos<size){auto n=::write(fd,bytes+pos,size-pos);if(n<0&&errno==EINTR)continue;if(n<=0)break;pos+=static_cast<size_t>(n);}
        bool ok=pos==size&&::fsync(fd)==0; if(::close(fd)!=0)ok=false;
        if(ok){fs::rename(temp,p);return 1;}
#endif
        fs::remove(temp);return 0;
    } catch(...) {std::error_code ec;if(!temp.empty())fs::remove(temp,ec);return 0;}
}
int af_dialog(int kind,char* out,size_t capacity) {
#ifdef _WIN32
    if(!out||capacity<2||kind<0||kind>4)return 0;
    wchar_t buffer[32768]={};
    const wchar_t* filter=kind==0?L"Imagens\0*.png;*.jpg;*.jpeg;*.bmp\0Todos os arquivos\0*.*\0\0":
        kind==1||kind==2?L"Projeto AnimaFace2D\0*.af2d\0\0":
        kind==3?L"Imagem PNG\0*.png\0\0":L"WAV PCM\0*.wav\0\0";
    OPENFILENAMEW ofn{};ofn.lStructSize=sizeof(ofn);ofn.hwndOwner=GetActiveWindow();
    ofn.lpstrFilter=filter;ofn.lpstrFile=buffer;ofn.nMaxFile=32768;
    ofn.Flags=OFN_EXPLORER|OFN_NOCHANGEDIR|OFN_PATHMUSTEXIST;
    bool save=kind==2||kind==3;
    if(save){ofn.Flags|=OFN_OVERWRITEPROMPT;ofn.lpstrDefExt=kind==2?L"af2d":L"png";}
    else ofn.Flags|=OFN_FILEMUSTEXIST;
    if(!(save?GetSaveFileNameW(&ofn):GetOpenFileNameW(&ofn)))return 0;
    int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,buffer,-1,out,static_cast<int>(capacity),nullptr,nullptr);
    return n>0;
#else
    (void)kind;(void)out;(void)capacity;return 0;
#endif
}
}
