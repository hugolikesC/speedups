// Render an original, static star field for the chart. Coordinates are 1600 × 1000.
const fs=require('fs'), path=require('path'), zlib=require('zlib');
const S=1.55,W=Math.round(1600*S),H=Math.round(1000*S),PI=Math.PI,TAU=2*PI;
const {sin,cos,sqrt,exp,log,pow,hypot}=Math;
let state=0x98ffa98e;
function r(){state^=state<<13;state^=state>>>17;state^=state<<5;return(state>>>0)/4294967296}
function g(){return sqrt(-2*log(1-r()))*cos(TAU*r())}
const pixels=new Float32Array(W*H*3),noise=new Float32Array(512*512).map(r);
const a=-.35,co=cos(a),si=sin(a),q=.675,ox=800,oy=511;
function at(x,y){return noise[((x&511)<<9)|(y&511)]}
function value(x,y){
  let i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j;
  u=u*u*(3-2*u); v=v*v*(3-2*v);
  return ((1-u)*at(i,j)+u*at(i+1,j))*(1-v)+((1-u)*at(i,j+1)+u*at(i+1,j+1))*v
}
function neb(x,y){
  let c=0.0,f=.5;for(let i=0;i<7;i++){c+=f*(value(x,y)-.5);let b=x*1.77+y*1.09+3;y=y*1.77-x*1.09;x=b;f*=.66}return c
}
const arm=R=>2.91*log(1+R/124)+.19;
function pt(R,t,w=0){
  let x=cos(t)*R,y=sin(t)*R*q+w;
  return [ox+x*co-y*si,oy+x*si+y*co]
}
for(let j=0;j<H;j++)for(let i=0;i<W;i++){
  let x=i/S-ox,y=j/S-oy,xx=x*co+y*si,yy=(y*co-x*si)/q,R=hypot(xx,yy),th=Math.atan2(yy,xx),p=3*(j*W+i),
  n=neb(xx/125,yy/120),nd=neb(xx/39-1,yy/34+19),f=th-arm(R)+n*.22+.042*nd,
  wing=pow(.5+.5*cos(2*f),7),streak=pow(.5+.5*cos(4*f-.45),16),line=pow(.5+.5*cos(2*f-.39),95),
  glow=exp(-R*R/352000),mist=exp(-R/380)*(1+1.45*n),tail=exp(-R/245),
  filament=(wing*.8+.32*streak+.38*line)*Math.max(.02,1+n*2.2+nd*.94)*glow,
  dust=(.36+pow(.5+.5*cos(2*f+.51),24))*(1.4*nd+.55*n+.49)*glow;
  let cloud=1.6*mist+.52*tail+filament*.98;
  let ice=.5+.5*cos(th-.21+R/124+nd),warm=exp(-R*R/18600),center=exp(-R/52),tiny=exp(-R/10);
  let hue=2.4+2.1*n,dis=1-Math.min(.8,Math.max(0,dust*.62)),fade=exp(-.22*Math.pow(Math.abs(x)/626,6)-.18*Math.pow(Math.abs(y)/464,8));
  let starveil=filament*dis*fade;
  pixels[p]=4.6+1.3*n+fade*cloud*8.3*dis+starveil*(19+21*ice)+warm*57+center*158+tiny*240;
  pixels[p+1]=7.2+hue+fade*cloud*10*dis+starveil*(17+14*(1-ice))+warm*25+center*136+tiny*300;
  pixels[p+2]=18+2.7*hue+fade*cloud*25*dis+starveil*(49+9*ice)+warm*18+center*59+tiny*260;
}
const colors=[[191,208,255],[137,185,255],[202,175,255],[255,217,184],[255,243,232],[120,240,255],[137,122,255]];
function spray(x,y,size,energy,c){
 x*=S;y*=S;size*=S;
 if(x<0||x>=W||y<0||y>=H)return;
 if(size<.44){let xx=x|0,yy=y|0,v=energy*(size/.44),k=3*(yy*W+xx);pixels[k]+=c[0]*v;pixels[k+1]+=c[1]*v;pixels[k+2]+=c[2]*v;return}
 let m=size*2.7,k0=-.5/(size*size);
 for(let j=Math.max(0,Math.floor(y-m));j<=Math.min(H-1,y+m);j++){
 let yy=(y-j)*(y-j);
 for(let i=Math.max(0,Math.floor(x-m));i<=Math.min(W-1,x+m);i++){
  let f=energy*exp(((x-i)*(x-i)+yy)*k0),k=3*(j*W+i); pixels[k]+=c[0]*f;pixels[k+1]+=c[1]*f;pixels[k+2]+=c[2]*f;
 }}
}
function star(x,y,s,v,c,big=false){
 spray(x,y,s*7,.037*v,c);spray(x,y,s*2.3,.32*v,c);spray(x,y,s,v*1.57,c);
 if(big){spray(x,y,s*.64,v,[255,255,255]);
 for(let j=0;j<4;j++)for(let k=1;k<16*s+2;k+=.6){
   let angle=j*PI/2+.052,b=exp(-k/(3.5*s))*.46*v;spray(x+cos(angle)*k,y+sin(angle)*k,.34,b,c);
 }}
}
for(let i=0;i<14300;i++){
 let x=r()*1600,y=r()*1000,s=pow(r(),9),m=r(),c=colors[(r()*5)|0];spray(x,y,.22+.4*s,(.05+.65*s)*(.53+.47*m),c)
}
for(let i=0;i<322000;i++){
 let R=pow(r(),.69)*810,j=(r()*4)|0,mode=i%9,dist=mode==0?1.2:mode<4?.25:.099;
 let t=arm(R)+j*PI*.5+g()*dist+(.03*sin(R/14))+(mode<4?.12:-.044);if(j%2)t+=.19;
 let [x,y]=pt(R,t,g()*(5+.009*R)),light=colors[R<102?(r()<.82?3:4):r()<.37?1:r()<.62?2:0];
 let brightness=(.018+.25*pow(r(),8))*exp(-R/427)*(j%2?.39:1);
 spray(x,y,.18+r()*.54,brightness,light)
}
for(let j=0;j<1100;j++){
 let R=pow(r(),.76)*690,t=arm(R)+((r()*4)|0)*PI*.5+g()*.161,
  [x,y]=pt(R,t,g()*8),d=2+r()*9,c=colors[r()<.22?5:(r()*4)|0];
  let obj=.35+1.01*r();
  spray(x,y,d,.034*obj,c);
  for(let i=0;i<78;i++)spray(x+g()*d,y+g()*d*.71,.18+r()*.48,(.02+.18*pow(r(),3))*obj,c);
}
for(let i=0;i<630;i++){
 let [x,y]=i<420?[r()*1600,r()*1000]:pt(r()*592,TAU*r()),s=.46+pow(r(),5)*.84;
 star(x,y,s,.7+.74*r(),colors[(r()*6)|0],i%11===0)
}
star(ox,oy,4.8,1.55,[255,211,159],true);
const raw=Buffer.alloc((W*3+1)*H)
for(let j=0;j<H;j++)for(let i=0;i<W;i++){
 let m=(j*W+i)*3,k=m+j+1,grain=(r()-.5)*2.2;
 for(let b=0;b<3;b++){let p=pixels[m+b];raw[k+b]=Math.min(255,Math.max(0,Math.round(255*(1-exp(-p/248))+grain)))}
}
const crcTable=Array.from({length:256},(_,v)=>{for(let i=0;i<8;i++)v=(v&1)?0xedb88320^(v>>>1):v>>>1;return v>>>0})
function chunk(id,b){
 let c=Buffer.alloc(b.length+12);c.writeUInt32BE(b.length);c.write(id,4);b.copy(c,8);let crc=-1;
 for(let i=4;i<b.length+8;i++)crc=crcTable[(crc^c[i])&255]^(crc>>>8);
 c.writeUInt32BE((crc^-1)>>>0,c.length-4);return c
}
let head=Buffer.alloc(13);head.writeUInt32BE(W);head.writeUInt32BE(H,4);head[8]=8;head[9]=2;
fs.writeFileSync(path.join(__dirname,'sky.png'),Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk("IHDR",head),chunk("IDAT",zlib.deflateSync(raw,{level:5})),chunk("IEND",Buffer.alloc(0))]));
console.log("Star field",W,H)
