// RSAM 0.2 | offline research benchmark. No RNG, service, production key handling or hardening.
// ABI restricted to the supplied q=2^16 experiments. All messages and coins are synthetic.
#include <cstdint>
#include <vector>
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <cassert>
using namespace std;
using Clock=chrono::steady_clock;
static inline int uscore(int x,int b) {
    return abs(((x+b/2)&(b-1))-b/2);
}
struct Kernel {
    int d,l,m,s,t,b,h,k,Q;
    const uint16_t *W,*D;
    const uint8_t *M;
    vector<int> masks,nextcol,first,part,weights;
    vector<uint16_t> y;
    vector<uint32_t> v;
    Kernel(int d,int l,int m,int s,int t,const uint16_t *W,const uint8_t *M,const uint16_t *D):
    d(d),l(l),m(m),s(s),t(t),b(1<<t),h(b/2),k(16-t),Q(1<<k),W(W),D(D),M(M),
    masks(d),nextcol(d),first(s,-1),part(1<<s),weights(d),y(d),v(l) {
        if(s)for(int i=0;i<d;i++){
            int a=0;
            for(int j=0;j<s;j++)a|=(W[j*d+i]&1)<<j;
            assert(a);
            masks[i]=a;
            int last=31-__builtin_clz((unsigned)a);
            nextcol[i]=first[last];first[last]=i;
        }
    }
    int flags(const int16_t *a,int mode){
        if(!s)return 0;
        const int c=b/4;
        for(int i=0;i<d;i++)weights[i]=uscore(y[i],b)-c;
        if(mode==1){
            int z=0;
            for(int j=0;j<s;j++){
                int sum=a[j]-c;
                for(int i=first[j];i!=-1;i=nextcol[i])
                    sum+=__builtin_parity((unsigned)(masks[i]&z)) ? -weights[i] : weights[i];
                if(sum>0)z|=1<<j;
            }
            return z;
        }
        // Walsh transform of the aggregated half-turn costs.
        fill(part.begin(),part.end(),0);
        for(int i=0;i<d;i++)part[masks[i]]+=weights[i];
        for(int j=0;j<s;j++)part[1<<j]+=a[j]-c;
        for(int h=1;h<(1<<s);h*=2)for(int i=0;i<(1<<s);i+=2*h)for(int j=0;j<h;j++){
            const int z=part[i+j],w=part[i+j+h];
            part[i+j]=z+w;part[i+j+h]=z-w;
        }
        return int(min_element(part.begin(),part.end())-part.begin());
    }
    int encrypt(const int16_t* a,const uint8_t* message,uint8_t* out,int mode) {
        fill(y.begin(),y.end(),0);
        for(int j=0;j<m;j++) {
            const uint16_t r=uint16_t(a[j]);
            for(int i=0;i<d;i++) y[i]=uint16_t(y[i]+uint32_t(r)*W[j*d+i]);
        }
        const int u=flags(a,mode);
        for(int j=0;j<s;j++) {
            uint16_t sub=uint16_t(h*((u>>j)&1));
            for(int i=0;i<d;i++)y[i]=uint16_t(y[i]-uint32_t(sub)*W[j*d+i]);
        }
        for(int j=0;j<l;j++){
            const uint16_t shift=uint16_t(uint32_t(message[j])<<15);
            for(int i=0;i<d;i++) y[i]^=uint16_t(shift*M[j*d+i]);
        }
        uint32_t word=0;int off=0,idx=0;
        for(int i=0;i<d;i++){
            word|=uint32_t(((y[i]+h)>>t)&(Q-1))<<off;
            off+=k;
            while(off>=8){out[idx++]=uint8_t(word);word>>=8;off-=8;}
        }
        if(off)out[idx]=uint8_t(word);
        return u;
    }
    void decrypt(const uint8_t* in,uint8_t* msg) {
        fill(v.begin(),v.end(),0);
        uint32_t word=0; int off=0,idx=0;
        for(int i=0;i<d;i++){
            while(off<k){word|=uint32_t(in[idx++])<<off;off+=8;}
            uint32_t ci=word&(Q-1);
            word>>=k;off-=k;
            for(int j=0;j<l;j++) v[j]+=ci*D[i*l+j];
        }
        for(int j=0;j<l;j++)msg[j]=uint8_t(((v[j]+Q/4)>>(k-1))&1);
    }
};
extern "C" int experiment(int d,int l,int m,int s,int t,int count,int mode,
 const uint16_t *W,const uint8_t *M,const uint16_t *D,
 const int16_t *coins,const uint8_t *messages,uint8_t *wires,int32_t *choices,
 int64_t *ns){
    if(d<=0||d>1024||l<=0||l>d||m<=0||m>16000||s<0||s>16||s>m||t<2||t>8||count<=0||mode<0||mode>2)
        return -1;
    Kernel K(d,l,m,s,t,W,M,D);
    int nb=(d*(16-t)+7)/8;
    vector<uint8_t> back(l);
    for(int j=0;j<count;j++){
        auto start=Clock::now();
        auto u=K.encrypt(coins+j*m,messages+j*l,wires+j*nb,mode);
        auto mid=Clock::now();
        K.decrypt(wires+j*nb,back.data());
        auto end=Clock::now();
        if(!equal(back.begin(),back.end(),messages+j*l))return j+1;
        choices[j]=u;
        ns[j*2]=chrono::duration_cast<chrono::nanoseconds>(mid-start).count();
        ns[j*2+1]=chrono::duration_cast<chrono::nanoseconds>(end-mid).count();
    }
    return 0;
}
