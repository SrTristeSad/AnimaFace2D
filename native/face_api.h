#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef _WIN32
#define AF_EXPORT __declspec(dllexport)
#else
#define AF_EXPORT __attribute__((visibility("default")))
#endif
#ifdef __cplusplus
extern "C" {
#endif
AF_EXPORT int af_version(void);
AF_EXPORT int af_deform(const double*,int,const int32_t*,int,const double*,int,double,double,double*,int);
AF_EXPORT int af_warp(const uint8_t*,size_t,const double*,const double*,int,const int32_t*,int,int,int,uint8_t*,size_t);
AF_EXPORT uint32_t af_crc32(const uint8_t*,size_t);
#ifdef __cplusplus
}
#endif
#ifdef __cplusplus
extern "C" {
#endif
// 1 success, 0 error/cancel; UTF-8 paths. Dialog is Windows-only.
AF_EXPORT int af_dialog(int kind,char* out,size_t capacity);
AF_EXPORT int af_file_size(const char* path,uint64_t* size);
AF_EXPORT int af_file_read(const char* path,uint8_t* bytes,size_t size);
AF_EXPORT int af_file_save(const char* path,const uint8_t* bytes,size_t size);
#ifdef __cplusplus
}
#endif
