// AnimaFace2D: original 2D CPU skinning and texture sampler, C++17.
// Standalone C ABI for LuaJIT; the legacy CPython adapter is compiled separately.
#ifndef AF_STANDALONE
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#endif
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace {
constexpr int point_count = 34, face_count = 26, max_triangles = 64;
constexpr double pi = 3.1415926535897932384626433832795;
struct Point { double x, y; };
struct Tri { std::int32_t a,b,c; };
static_assert(sizeof(Point)==2*sizeof(double) && sizeof(Tri)==3*sizeof(std::int32_t));
using Points = std::array<Point,point_count>;
using Triangles = std::array<Tri,max_triangles>;
Point operator+(Point a,Point b) noexcept {return {a.x+b.x,a.y+b.y};}
Point operator-(Point a,Point b) noexcept {return {a.x-b.x,a.y-b.y};}
Point operator*(Point a,double s) noexcept {return {a.x*s,a.y*s};}
double cross(Point a,Point b) noexcept {return a.x*b.y-a.y*b.x;}
double area(const Points& p, Tri t) noexcept {return cross(p[t.b]-p[t.a],p[t.c]-p[t.a]);}
bool same(Point a,Point b) noexcept {return a.x==b.x && a.y==b.y;}
bool valid(Point p) noexcept {return std::isfinite(p.x)&&std::isfinite(p.y)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;}
#ifndef AF_STANDALONE
struct Buffer {
    Py_buffer view{};
    ~Buffer(){if(view.obj)PyBuffer_Release(&view);}
    Buffer()=default;
    Buffer(const Buffer&)=delete;
    Buffer& operator=(const Buffer&)=delete;
    bool read(PyObject* obj){
        // Immutable bytes are required: the GIL is released during rasterization.
        if (!PyBytes_Check(obj)){
            PyErr_SetString(PyExc_TypeError,"Native mesh inputs must be immutable bytes");return false;
        }
        return PyObject_GetBuffer(obj,&view,PyBUF_SIMPLE)==0;
    }
};
bool points_from(const Buffer& buf,Points& p){
    if(buf.view.len!=static_cast<Py_ssize_t>(sizeof(p))){PyErr_SetString(PyExc_ValueError,"Invalid vertex buffer length");return false;}
    std::memcpy(p.data(),buf.view.buf,sizeof(p));
    for(auto v:p)if(!valid(v)){PyErr_SetString(PyExc_ValueError,"Invalid vertex coordinates");return false;}
    return true;
}
bool tris_from(const Buffer& buf,Triangles& t,int& count,const Points& p){
    const auto size=static_cast<Py_ssize_t>(sizeof(Tri));
    if(buf.view.len<=0||buf.view.len%size||buf.view.len/size>max_triangles){
        PyErr_SetString(PyExc_ValueError,"Invalid triangle buffer length");return false;
    }
    count=static_cast<int>(buf.view.len/size);
    std::memcpy(t.data(),buf.view.buf,static_cast<std::size_t>(buf.view.len));
    for(int i=0;i<count;++i){
        auto v=t[i];
        if(v.a<0||v.a>=point_count||v.b<0||v.b>=point_count||v.c<0||v.c>=point_count||std::abs(area(p,v))<1e-9){
            PyErr_SetString(PyExc_ValueError,"Invalid triangle index or degenerate mesh");return false;
        }
    }
    return true;
}
#endif
struct Pose {double open,smile,brows,blink_l,blink_r,turn,tilt,round,wide;};
#ifndef AF_STANDALONE
bool pose_from(PyObject* o, Pose& p){
    if(!PyTuple_Check(o)||PyTuple_GET_SIZE(o)!=9){PyErr_SetString(PyExc_ValueError,"Invalid pose length");return false;}
    double values[9];
    for(int i=0;i<9;++i){
        auto obj=PyTuple_GET_ITEM(o,i);
        if(PyBool_Check(obj)){PyErr_SetString(PyExc_ValueError,"Invalid pose value");return false;}
        values[i]=PyFloat_AsDouble(obj);
        if(PyErr_Occurred())return false;
        double lo=(i==0||i==3||i==4||i==7||i==8)?0.:-1.;
        if(!std::isfinite(values[i])||values[i]<lo||values[i]>1.){PyErr_SetString(PyExc_ValueError,"Invalid pose value");return false;}
    }
    p={values[0],values[1],values[2],values[3],values[4],values[5],values[6],values[7],values[8]};
    return true;
}
#endif
Points deform_points(const Points& original,const Triangles& tris,int count,Pose pose,double intensity,double aspect) noexcept{
    Points p=original;
    const double mw=std::max(.01,std::abs(p[24].x-p[22].x));
    const double mh=std::max(.01,std::abs(p[25].y-p[23].y));
    p[25].y+=mw*aspect*.34*pose.open;p[4].y+=mw*aspect*.20*pose.open;
    p[3].y+=mw*aspect*.12*pose.open;p[5].y+=mw*aspect*.12*pose.open;
    p[22].y-=mw*aspect*.17*pose.smile;p[24].y-=mw*aspect*.17*pose.smile;
    p[22].x-=mw*.09*pose.smile;p[24].x+=mw*.09*pose.smile;p[23].y-=mh*.12*pose.smile;
    const double round=mw*(.20*pose.round-.10*pose.wide);
    p[22].x+=round;p[24].x-=round;p[23].y-=mh*.35*pose.round;
    const double brow=std::max(.015,std::abs(p[11].y-p[6].y))*.6*pose.brows;
    for(int i=6;i<10;++i)p[i].y-=brow;
    auto blink=[&](int a,int b,double amount){
        Point m=(p[a]+p[b])*.5;
        p[a]=p[a]+(m-p[a])*amount*.88;p[b]=p[b]+(m-p[b])*amount*.88;
    };
    blink(11,13,pose.blink_l);blink(15,17,pose.blink_r);
    Point center=(p[1]+p[4])*.5;
    if(pose.turn){
        for(int i=0;i<face_count;++i)p[i].x=center.x+(p[i].x-center.x)*(1-.13*std::abs(pose.turn));
        const double fw=std::max(.05,std::abs(p[2].x-p[0].x));
        for(int i=0;i<face_count;++i)p[i].x+=fw*.055*pose.turn;
        for(int i=18;i<22;++i)p[i].x+=fw*.12*pose.turn;
    }
    if(pose.tilt){
        double angle=12*pose.tilt*pi/180,co=std::cos(angle),si=std::sin(angle);
        for(int i=0;i<face_count;++i){
            double x=(p[i].x-center.x)*aspect,y=p[i].y-center.y;
            p[i]={ (x*co-y*si)/aspect+center.x,x*si+y*co+center.y};
        }
    }
    Points delta{},candidate{};
    std::array<double,max_triangles> areas{};
    for(int i=0;i<point_count;++i)delta[i]=(p[i]-original[i])*intensity;
    for(int i=0;i<count;++i)areas[i]=area(original,tris[i]);
    double factor=1.;
    for(int step=0;step<16;++step,factor*=.5){
        bool ok=true;
        for(int i=0;i<point_count;++i){
            candidate[i]=original[i]+delta[i]*factor;
            if(!valid(candidate[i]))ok=false;
        }
        if(!ok)continue;
        for(int i=0;i<count;++i){
            const double ratio=area(candidate,tris[i])/areas[i];
            if(!(ratio>=.16&&ratio<=5)){ok=false;break;}
        }
        if(ok)return candidate;
    }
    return original;
}
#ifndef AF_STANDALONE
PyObject* deform(PyObject*,PyObject* args){
    PyObject *vertices,*triangles,*pose;
    double intensity,aspect;
    if(!PyArg_ParseTuple(args,"OOOdd",&vertices,&triangles,&pose,&intensity,&aspect))return nullptr;
    Buffer vb,tb;Points p;Triangles t;int count;Pose controls;
    if(!std::isfinite(intensity)||intensity<0||intensity>1||!std::isfinite(aspect)||aspect<=0){
        PyErr_SetString(PyExc_ValueError,"Invalid deformation intensity or aspect");return nullptr;
    }
    if(!vb.read(vertices)||!tb.read(triangles)||!points_from(vb,p)||!tris_from(tb,t,count,p)||!pose_from(pose,controls))return nullptr;
    Points result=deform_points(p,t,count,controls,intensity,aspect);
    return PyBytes_FromStringAndSize(reinterpret_cast<const char*>(result.data()),sizeof(result));
}

#endif
using Byte=std::uint8_t;
inline Byte rounded(double x) noexcept {return static_cast<Byte>(std::clamp(x+.5,0.,255.));}
inline void sample(const Byte* src,Byte* dst,int width,int height,double x,double y) noexcept {
    // Coordinates are pixel centers; clamp at image limits instead of injecting transparent borders.
    x=std::clamp(x-.5,0.,static_cast<double>(width-1));y=std::clamp(y-.5,0.,static_cast<double>(height-1));
    int ix=static_cast<int>(x),iy=static_cast<int>(y),jx=std::min(ix+1,width-1),jy=std::min(iy+1,height-1);
    double dx=x-ix,dy=y-iy;
    const Byte* a=src+(static_cast<std::size_t>(iy)*width+ix)*4;
    const Byte* b=src+(static_cast<std::size_t>(iy)*width+jx)*4;
    const Byte* c=src+(static_cast<std::size_t>(jy)*width+ix)*4;
    const Byte* d=src+(static_cast<std::size_t>(jy)*width+jx)*4;
    // Fast opaque path; translucent textures use premultiplied weights to prevent dark halos.
    if((a[3]&b[3]&c[3]&d[3])==255){
        for(int k=0;k<3;++k){
            double upper=a[k]+(b[k]-a[k])*dx,lower=c[k]+(d[k]-c[k])*dx;
            dst[k]=rounded(upper+(lower-upper)*dy);
        }
        dst[3]=255;return;
    }
    const double wa=(1-dx)*(1-dy)*a[3],wb=dx*(1-dy)*b[3],wc=(1-dx)*dy*c[3],wd=dx*dy*d[3];
    const double alpha=wa+wb+wc+wd;
    dst[3]=rounded(alpha);
    if(!dst[3]){dst[0]=dst[1]=dst[2]=0;return;}
    const double inv=1/alpha;
    for(int k=0;k<3;++k)dst[k]=rounded((wa*a[k]+wb*b[k]+wc*c[k]+wd*d[k])*inv);
}
void raster(const Byte* source,Byte* result,int width,int height,const Points& src,const Points& dst,const Triangles& tris,int count) noexcept {
    for(int i=0;i<count;++i){
        Tri t=tris[i];
        if(same(src[t.a],dst[t.a])&&same(src[t.b],dst[t.b])&&same(src[t.c],dst[t.c]))continue;
        auto px=[&](Point p){return Point{p.x*width,p.y*height};};
        Point a=px(dst[t.a]),b=px(dst[t.b]),c=px(dst[t.c]),s=px(src[t.a]),u=px(src[t.b])-s,v=px(src[t.c])-s;
        Point e=b-a,f=c-a;
        double det=cross(e,f);
        if(std::abs(det)<1e-12)continue;
        Point step_x=(u*f.y-v*e.y)*(1/det),step_y=(v*e.x-u*f.x)*(1/det);
        const int y0=std::max(0,static_cast<int>(std::ceil(std::min({a.y,b.y,c.y})-.5-1e-9)));
        const int y1=std::min(height,static_cast<int>(std::floor(std::max({a.y,b.y,c.y})-.5+1e-9))+1);
        const Point p[3]={a,b,c};
        for(int y=y0;y<y1;++y){
            double left=std::numeric_limits<double>::infinity(),right=-left;
            const double yc=y+.5;
            // A triangle intersects a horizontal pixel-center scanline in one interval.
            for(int j=0;j<3;++j){
                Point q=p[j],r=p[(j+1)%3];
                if(yc<std::min(q.y,r.y)-1e-9||yc>std::max(q.y,r.y)+1e-9)continue;
                if(std::abs(r.y-q.y)<1e-12){left=std::min({left,q.x,r.x});right=std::max({right,q.x,r.x});continue;}
                // The tolerance above may admit a point just beyond an endpoint.
                // Clamp the edge parameter before multiplying by a potentially long edge.
                double fraction=std::clamp((yc-q.y)/(r.y-q.y),0.,1.);
                double x=q.x+fraction*(r.x-q.x);
                left=std::min(left,x);right=std::max(right,x);
            }
            if(left>right)continue;
            int x0=std::clamp(static_cast<int>(std::ceil(left-.5-1e-9)),0,width);
            int x1=std::clamp(static_cast<int>(std::floor(right-.5+1e-9))+1,0,width);
            if(x0>=x1)continue;
            Point coord=s+step_x*(x0+.5-a.x)+step_y*(yc-a.y);
            Byte* out=result+(static_cast<std::size_t>(y)*width+x0)*4;
            for(int x=x0;x<x1;++x,out+=4){
                sample(source,out,width,height,coord.x,coord.y);
                coord=coord+step_x;
            }
        }
    }
}
#ifndef AF_STANDALONE
PyObject* warp(PyObject*,PyObject* args){
    PyObject *pixels,*vertices,*destination,*triangles;int width,height;
    if(!PyArg_ParseTuple(args,"OOOOii",&pixels,&vertices,&destination,&triangles,&width,&height))return nullptr;
    if(width<2||height<2||static_cast<std::uint64_t>(width)*height>64'000'000){
        PyErr_SetString(PyExc_ValueError,"Invalid image dimensions");return nullptr;
    }
    Buffer pb,vb,db,tb;Points p,d;Triangles ts;int n;
    if(!pb.read(pixels)||!vb.read(vertices)||!db.read(destination)||!tb.read(triangles)
       ||!points_from(vb,p)||!points_from(db,d)||!tris_from(tb,ts,n,p))return nullptr;
    const auto bytes=static_cast<Py_ssize_t>(width)*height*4;
    if(pb.view.len!=bytes){PyErr_SetString(PyExc_ValueError,"Invalid RGBA buffer length");return nullptr;}
    for(int i=0;i<n;++i){
        double ratio=area(d,ts[i])/area(p,ts[i]);
        if(!(ratio>=.16&&ratio<=5.)){PyErr_SetString(PyExc_ValueError,"Invalid deformed triangle");return nullptr;}
    }
    PyObject* output=PyBytes_FromStringAndSize(nullptr,bytes);
    if(!output)return nullptr;
    auto* src=static_cast<const Byte*>(pb.view.buf);
    auto* dst=reinterpret_cast<Byte*>(PyBytes_AS_STRING(output));
    // All inputs are immutable and pinned; write only to a newly owned output.
    Py_BEGIN_ALLOW_THREADS
    std::memcpy(dst,src,static_cast<std::size_t>(bytes));
    raster(src,dst,width,height,p,d,ts,n);
    Py_END_ALLOW_THREADS
    return output;
}
PyMethodDef methods[]={{"deform",deform,METH_VARARGS,"Deform normalized 2D vertices."},{"warp_rgba",warp,METH_VARARGS,"Rasterize inverse affine triangles into RGBA."},{nullptr,nullptr,0,nullptr}};
PyModuleDef module={PyModuleDef_HEAD_INIT,"_face_native","Original native 2D facial motor.",-1,methods,nullptr,nullptr,nullptr,nullptr};
}
PyMODINIT_FUNC PyInit__face_native(){return PyModule_Create(&module);}
#else
} // namespace
#include "../../../../native/face_api.h"

namespace {
bool read_mesh(const double* vertices, int vertex_len, const int32_t* indices,
               int index_len, Points& points, Triangles& triangles, int& count) noexcept {
    if (!vertices || !indices || vertex_len != point_count*2 || index_len <= 0 ||
        index_len%3 || index_len/3 > max_triangles) return false;
    for (int i=0;i<point_count;++i) {
        points[i]={vertices[i*2],vertices[i*2+1]};
        if(!valid(points[i])) return false;
    }
    count=index_len/3;
    for(int i=0;i<count;++i) {
        Tri t={indices[i*3],indices[i*3+1],indices[i*3+2]};
        if(t.a<0||t.a>=point_count||t.b<0||t.b>=point_count||t.c<0||t.c>=point_count ||
           std::abs(area(points,t))<1e-9) return false;
        triangles[i]=t;
    }
    return true;
}
}
extern "C" {
int af_version() {return 1;}
int af_deform(const double* vertices,int vertex_len,const int32_t* indices,int index_len,
              const double* controls,int controls_len,double intensity,double aspect,double* out,int out_len) {
    Points p;Triangles t;int n;
    if (!controls || controls_len!=9 || !out || out_len!=point_count*2 ||
        !std::isfinite(intensity)||intensity<0||intensity>1||!std::isfinite(aspect)||aspect<=0 ||
        !read_mesh(vertices,vertex_len,indices,index_len,p,t,n)) return 0;
    for (int i=0;i<9;++i) {
        double min=(i==0||i==3||i==4||i==7||i==8)?0.:-1.;
        if(!std::isfinite(controls[i])||controls[i]<min||controls[i]>1) return 0;
    }
    Pose pose={controls[0],controls[1],controls[2],controls[3],controls[4],controls[5],controls[6],controls[7],controls[8]};
    auto result=deform_points(p,t,n,pose,intensity,aspect);
    for(int i=0;i<point_count;++i){out[2*i]=result[i].x;out[2*i+1]=result[i].y;}
    return 1;
}
int af_warp(const uint8_t* source,size_t source_len,const double* vertices,const double* destination,
            int vertex_len,const int32_t* indices,int index_len,int width,int height,uint8_t* out,size_t out_len) {
    Points p,d;Triangles t;int n;
    if(!source||!destination||!out||source==out||width<2||height<2||
       static_cast<uint64_t>(width)*height>64000000 || !read_mesh(vertices,vertex_len,indices,index_len,p,t,n)) return 0;
    size_t bytes=static_cast<size_t>(width)*height*4;
    if(source_len!=bytes||out_len!=bytes) return 0;
    for(int i=0;i<point_count;++i){d[i]={destination[i*2],destination[i*2+1]};if(!valid(d[i]))return 0;}
    for(int i=0;i<n;++i){double ratio=area(d,t[i])/area(p,t[i]);if(!(ratio>=.16&&ratio<=5.)) return 0;}
    std::memcpy(out,source,bytes);
    raster(source,out,width,height,p,d,t,n);
    return 1;
}
uint32_t af_crc32(const uint8_t* bytes,size_t len) {
    static const auto table=[](){
        std::array<uint32_t,256> t{};
        for(uint32_t i=0;i<256;++i){uint32_t c=i;for(int j=0;j<8;++j)c=(c&1)?(c>>1)^0xedb88320u:c>>1;t[i]=c;}
        return t;
    }();
    uint32_t c=0xffffffffu;
    for(size_t i=0;i<len;++i)c=table[(c^bytes[i])&255]^(c>>8);
    return c^0xffffffffu;
}
}
#endif
