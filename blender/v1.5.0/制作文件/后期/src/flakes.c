/* Depth-aware particle raster. c[] = u v z r coc dx dy opacity r g b.
   Uniform circular bokeh core for defocused particles, short exposure
   line-integral for focused crystals. All channels are scene-linear. */
#include <math.h>
#include <stdint.h>
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
static inline float sat(float x) {return fminf(1.0f,fmaxf(0.0f,x));}
static inline float ss(float x){x=sat(x);return x*x*(3.f-2.f*x);}
API void drawflakes(float *im,const float *depth,int w,int h,const float *src,int n){
 for(int j=0;j<n;j++,src+=11){
  float cx=src[0],cy=src[1],z=src[2],r=src[3],def=src[4],vx=src[5],vy=src[6],op=src[7];
  float len=sqrtf(vx*vx+vy*vy+.00001f);
  float rad=sqrtf(r*r+def*def+.36f);
  float blur=sat((def-r*.7f)/2.84f);
  float range=rad*(1.8f-.54f*blur)+1.5f;
  int x0=fmaxf(0,floorf(cx-range-.505f*fabsf(vx))),x1=fminf(w-1,ceilf(cx+range+.505f*fabsf(vx)));
  int y0=fmaxf(0,floorf(cy-range-.505f*fabsf(vy))),y1=fminf(h-1,ceilf(cy+range+.505f*fabsf(vy)));
  if(x1<x0 || y1<y0)continue;
  float unitx=vx/len,unity=vy/len;
  float l=len*.5f,inv=1.0f/rad;
  float fac=op*(r*r/(rad*rad))*(1.0f/sqrtf(1.0f+(len*inv)*(len*inv)*.345f));
  if(fac<.0022f)continue;
  for(int y=y0;y<=y1;y++){
   float dy=(float)y+.5f-cy;
   for(int x=x0;x<=x1;x++){
    int off=y*w+x;
    float occ=ss((depth[off]-z)*62.f);
    if(occ<.00005f)continue;
    float dx=x+.5f-cx;
    float tx=(dx*unitx+dy*unity);
    float along=fmaxf(fabsf(tx)-l,0.f);
    float across=dx*unity-dy*unitx;
    float d2=(along*along+across*across)*inv*inv;
    if(d2>3.95f)continue;
    float focus=expf(-1.38f*d2);
    float aperture=ss((1.34f-d2)*1.98f)*(.69f+.23f*d2);
    float q=fac*occ*((1-blur)*focus+blur*aperture);
    q=fminf(.84f,q);
    if(q<.0002f)continue;
    float *p=im+off*3;
    float glow=fminf(.7f,.054f*p[0]+.045f*p[1]);
    p[0]+=(src[8]+glow-p[0]*.82f)*q;
    p[1]+=(src[9]+glow*.51f-p[1]*.82f)*q;
    p[2]+=(src[10]+glow*.22f-p[2]*.82f)*q;
   }
  }
 }
}
