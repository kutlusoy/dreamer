// Dreamer realtime player. Only numeric project data enters the compiler.
#include <math.h>
#include <stdint.h>
#include "project.h"
#include "voice.h"
enum {W=384, H=216};
#define RATE 24000
#define TAU 6.28318530718
#define COUNT(a) (sizeof(a)/sizeof((a)[0]))
static uint32_t pixels[H][W];
static uint32_t rng = SEED;

#ifdef TRACKS
// Mix only intersections with this callback's time window.
static void instruments(double (*bus)[2], int start, int count) {
    for (unsigned j=0; j<COUNT(notes); ++j) {
        const struct Note *p=&notes[j];
        if (p->start>=start+count) break;
        if (p->end<=start) continue;
        int patch=p->patch, family=patch/8;
        double hz=440*exp2((p->key-69)/12.);
        double amp=.32*p->vel/127*p->level;
        double left=amp*sqrt(1-p->pan/100.), right=amp*sqrt(1+p->pan/100.);
        for (int n=p->start>start?p->start:start; n<p->end && n<start+count; n++) {
            double t=(n-p->start)/(double)RATE, wave;
            if(p->drum || patch==47) {
                int key=p->drum?p->drum:44;
                double tone=patch==47?hz:key<=36?52:85+(key-35)*8;
                double noise=sin(12.9898*(n-p->start))*43758.5453;
                double w=(key<=36 || patch==47)?.04:
                    (key==38 || key==39 || key==40 || key==42 || key==44 ||
                     key==46 || key==49 || key==51 || key==57)?.88:.34;
                wave=((1-w)*sin(TAU*(tone*t+2*(1-exp(-55*t))))+
                      w*(2*(noise-floor(noise))-1))*exp(-(patch==47?6:10+key%7)*t);
            } else {
                const float *s=shapes[patch];
                double phase=TAU*hz*t, harmonic=1;
                if(family>=5 && family<=9) phase+=.12*sin(TAU*5*t);
                wave=sin(phase);
                for(int k=2;k<7;k++) {
                    harmonic*=s[2];
                    if((patch==71 || patch==80) && k%2==0) continue;
                    double ratio=family==1 || family==14?k+.033*k*k:k;
                    wave+=harmonic*sin(phase*ratio)*(.6+.4*cos(patch*k));
                }
                wave*=(1-exp(-t/s[0]))*exp(-s[1]*t);
            }
            wave*=fmin(1,(p->end-n)*45./RATE);
            bus[n-start][0]+=wave*left;
            bus[n-start][1]+=wave*right;
        }
    }
}
#endif

static void sound(int16_t *out, int start, int count) {
#ifdef TRACKS
    double bus[1024][2]={0};
    while(count>1024) {
        sound(out,start,1024);
        start+=1024;
        count-=1024;
        out+=2048;
    }
    instruments(bus,start,count);
#else
    const double bus[1][2]={{0}};
#endif
    double root = 55*exp2((SEED%5)/12.);
    for(int n=start;n<start+count;n++) {
        double t=n/(double)RATE, b=t*BPM/60;
        double u=(b-floor(b))*60/BPM, v=(b*2-floor(b*2))*30/BPM;
        double kick=sin(TAU*(47*u+3*(1-exp(-42*u))))*exp(-10*u);
        rng=1664525*rng+1013904223;
        double hat=((rng>>16)/16384.-2)*exp(-45*(b+.5-floor(b+.5)));
        double freq=root*exp2(chords[(int)(b/4)%COUNT(chords)]/12.);
        double bass=sin(TAU*freq*u)*(.5-.5*cos(TAU*b));
        double phase=TAU*freq*4*exp2(melody[(int)(2*b)%COUNT(melody)]/12.)*v;
        double lead=.44*sin(TAU*b)*exp(-8*v)*levels[2];
        double mix=(.65*kick+.085*hat)*levels[0]+.32*bass*levels[1];
#ifdef VOCALS
        int offset=offsets[n/RATE];
        if(offset>=0) {
            int sample=n%RATE/3;
            const unsigned char *block=voice+offset+17*(sample/32);
            int code=(block[1+sample%32/2]>>(4*(sample%2)))&15;
            mix+=SAMPLE_GAIN*(code-7)*block[0]/700.;
        }
#endif
        double gain=29000*fmin(1,(SECONDS-t)*2);
#ifdef TRACKS
        int i=n-start;
#else
        int i=0;
#endif
        *out++=gain*tanh((mix+bus[i][0]+lead*sin(phase*.998))*.01);
        *out++=gain*tanh((mix+bus[i][1]+lead*sin(phase*1.002))*.01);
    }
}

static void frame(double t) {
    double b=t*BPM/60, pos=t*COUNT(scenes)/SECONDS;
    const unsigned char *scene=scenes[(int)pos];
    double a=.35*t+SEED%100, pulse=exp(-6*(b-floor(b)));
    double fade=fmin(1,14*fmin(pos-floor(pos),1-pos+floor(pos)));
    for(int j=0;j<H;j++) {
        uint32_t *row=pixels[j], prev[W];
        double y=(2*j+1-H)/(double)H;
        for(int i=0;i<W;i++) {
            double x=(2*i+1-W)/(double)H, r=sqrt(x*x+y*y+.0001), light=0,hue;
            if(scene[0]==0) {
                double X=x-.24*sin(a*2), Y=y-.17*cos(a*3), R=sqrt(X*X+Y*Y+.001);
                double angle=atan2(Y,X)+a+.38*sin(4*R-a), z=5/R+4*b;
                light=(.15+exp(-22*fabs(sin(9*angle)))+exp(-9*fabs(sin(z))))*
                      (1-exp(-6*R))+.9*exp(-7*R);
                hue=.5+.5*cos(3*angle+z*.3);
            } else if(scene[0]==1) {
                for(int k=0;k<6;k++) {
                    double v=fabs(y+.36*sin(2*x+a+k*.3)+.19*cos(4*x-3*a+k*.24));
                    light+=.12*exp(-6*v)+.45*exp(-95*v);
                }
                hue=.5+.5*sin(3*x+2*a+y);
            } else {
                double angle=atan2(y,x), R=r-.48-.018*pulse;
                double corona=sin(17*angle+a*8)+cos(31*angle-a*6)+sin(57*angle+3*a);
                light=exp(-38*fabs(R))+(R>0)*exp(-6*R)*(.57+.14*corona);
                double U=x+.32*y,V=(y-.24*x)*5, ring=sqrt(U*U+V*V);
                light+=(y>.24*x-(R>0)*2)*exp(-13*fabs(ring-.92))*(.6+.4*cos(94*ring-4*b));
                hue=.5+.5*cos(angle+a);
            }
            double stars=fmax(0,sin(x*391+y*127)*cos(x*79-y*433)-.996)*180;
            double intensity=(light*(1+.35*pulse)+stars+.045*exp(-r))*fade;
            uint32_t color=0;
            for(int k=0;k<3;k++) {
                double c=colors[0][k]*(1-hue)+colors[1][k]*hue;
                color=color*256+(unsigned)fmin(255,c*intensity+(k==2?13:3+k));
            }
            row[i]=color;
        }
        for(int k=1;k<25 && scene[k];k+=2) {
            int op=scene[k], amount=scene[k+1];
            if(op==4 && !(j%2)) continue;
            for(int i=0;i<W;i++) prev[i]=row[i];
            for(int i=op==1?W/2:0;i<W;i++) {
                uint32_t dst=op==1?prev[W-1-i]:op==2?prev[(i+W-W/14)%W]:
                             op==3?prev[i]^0xffffff:0;
                row[i]=0;
                for(int shift=0;shift<24;shift+=8)
                    row[i]|=((((prev[i]>>shift)&255)*(100-amount)+
                              ((dst>>shift)&255)*amount)/100)<<shift;
            }
        }
    }
}

#ifdef _WIN32
#include <windows.h>
#include <mmsystem.h>
#define CHUNK 1200
static WAVEHDR buffers[6];
static int16_t samples[6][CHUNK*2];

static LRESULT CALLBACK events(HWND window,UINT msg,WPARAM key,LPARAM data) {
    if(msg==WM_DESTROY || (msg==WM_KEYDOWN && key==VK_ESCAPE)) {
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProc(window,msg,key,data);
}

int WINAPI WinMain(HINSTANCE instance,HINSTANCE old,LPSTR args,int show) {
    WNDCLASS wc={0};
    wc.lpfnWndProc=events;
    wc.hInstance=instance;
    wc.lpszClassName="Dreamer";
    wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    RegisterClass(&wc);
    HWND win=CreateWindow("Dreamer","Dreamer",WS_OVERLAPPEDWINDOW|WS_VISIBLE,
                          CW_USEDEFAULT,CW_USEDEFAULT,976,579,NULL,NULL,instance,NULL);
    if(!win) return 1;
    BITMAPINFO info={{sizeof(BITMAPINFOHEADER),W,-H,1,32,BI_RGB}};
    WAVEFORMATEX fmt={WAVE_FORMAT_PCM,2,RATE,RATE*4,4,16,0};
    HWAVEOUT device;
    int audio=!waveOutOpen(&device,WAVE_MAPPER,&fmt,0,0,CALLBACK_NULL);
    DWORD begin=GetTickCount();
    int next=0;
    while(1) {
        MSG msg;
        while(PeekMessage(&msg,NULL,0,0,PM_REMOVE)) {
            if(msg.message==WM_QUIT) goto end;
            DispatchMessage(&msg);
        }
        while(audio && next<SECONDS*RATE) {
            int i=next/CHUNK%6;
            WAVEHDR *buf=&buffers[i];
            if(buf->dwFlags&WHDR_INQUEUE) break;
            sound(samples[i],next,CHUNK);
            buf->lpData=(LPSTR)samples[i];
            buf->dwBufferLength=sizeof(samples[i]);
            if(!(buf->dwFlags&WHDR_PREPARED)) waveOutPrepareHeader(device,buf,sizeof(*buf));
            if(waveOutWrite(device,buf,sizeof(*buf))) goto end;
            next+=CHUNK;
        }
        double t=(GetTickCount()-begin)/1000.;
        if(t>=SECONDS) break;
        frame(t);
        RECT rect;
        GetClientRect(win,&rect);
        HDC dc=GetDC(win);
        StretchDIBits(dc,0,0,rect.right,rect.bottom,0,0,W,H,pixels,&info,DIB_RGB_COLORS,SRCCOPY);
        ReleaseDC(win,dc);
        Sleep(1);
    }
end:
    if(audio) {
        waveOutReset(device);
        for(int i=0;i<6;i++) waveOutUnprepareHeader(device,&buffers[i],sizeof(WAVEHDR));
        waveOutClose(device);
    }
    return 0;
}
#else
#include <SDL.h>
static void fill(void *state, Uint8 *stream, int bytes) {
    int *cursor=state;
    int count=bytes/4, remaining=SECONDS*RATE-*cursor;
    if(count>remaining) count=remaining;
    SDL_memset(stream,0,bytes);
    sound((int16_t*)stream,*cursor,count);
    *cursor+=count;
}

int main(int argc, char **argv) {
    if(SDL_Init(SDL_INIT_VIDEO)) return 1;
    SDL_Window *window=SDL_CreateWindow("Dreamer",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,
                                        960,540,SDL_WINDOW_RESIZABLE);
    if(!window) return 1;
    SDL_Renderer *renderer=SDL_CreateRenderer(window,-1,SDL_RENDERER_SOFTWARE);
    if(!renderer) return 1;
    SDL_RenderSetLogicalSize(renderer,W,H);
    SDL_Texture *texture=SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGB888,
                                           SDL_TEXTUREACCESS_STREAMING,W,H);
    if(!texture) return 1;
    int cursor=0;
    SDL_AudioSpec spec={.freq=RATE,.format=AUDIO_S16SYS,.channels=2,.samples=1024,
                        .callback=fill,.userdata=&cursor};
    SDL_AudioDeviceID device=0;
    if(!SDL_InitSubSystem(SDL_INIT_AUDIO)) device=SDL_OpenAudioDevice(NULL,0,&spec,NULL,0);
    if(device) SDL_PauseAudioDevice(device,0);
    Uint32 begin=SDL_GetTicks();
    while(1) {
        SDL_Event event;
        while(SDL_PollEvent(&event))
            if(event.type==SDL_QUIT || (event.type==SDL_KEYDOWN && event.key.keysym.sym==SDLK_ESCAPE))
                goto end;
        double t=(SDL_GetTicks()-begin)/1000.;
        if(t>=SECONDS) break;
        frame(t);
        SDL_UpdateTexture(texture,NULL,pixels,W*4);
        SDL_RenderClear(renderer);
        SDL_RenderCopy(renderer,texture,NULL,NULL);
        SDL_RenderPresent(renderer);
        SDL_Delay(1);
    }
end:
    if(device) SDL_CloseAudioDevice(device);
    SDL_DestroyTexture(texture);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}
#endif
