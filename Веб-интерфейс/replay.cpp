#define main original_main
#include "../Электронное приложение/medlab.cpp"
#undef main
int main(){
 cout<<"[";
 for(int i=0;i<3;i++){
 if(i)cout<<",";
 Lab l(i==2?"33333":"22223",i==2?48:12,1100400,7,3,.01,i==0?.5:1.,5.);
 int from=(7*1440+720)*180, count=0,late=0;double sum=0;
 cout<<"[";
 for(int t=0;t<from+3600;t++){
 double tm=t/180.;
 while(!l.events.empty()&&l.events.top().time<=tm){
 auto e=l.events.top();l.events.pop();l.now=e.time;
 if(t>=from&&e.kind==LoaderDone&&l.cargo[e.carrier]>=0){
 double dt=l.now-l.samples[l.cargo[e.carrier]].arrival;count++;sum+=dt;late+=dt>60;}
 l.process(e);}
 l.now=tm;
 for(auto &g:l.gates[t%5])l.gate(g,(((g.coordinate-t)/5)%48+48)%48);
 if(t<from)continue;
 if(t>from)cout<<",";
 cout<<"["<<l.prepared.size()<<","<<count<<","<<late<<","<<(count?sum/count:0)<<",[";
 for(int b=0;b<6;b++){
 if(b)cout<<",";
 cout<<"["<<l.waiting[b].size()<<","<<l.output[b].size();
 if(!b)cout<<","<<(l.loader>=0);
 for(auto &d:l.devices[b])cout<<","<<(d.down?2:d.busy?1:0);
 cout<<"]";}
 cout<<"],[";
 bool first=true;
 for(int j=0;j<48;j++){
 int c=l.ring[j];if(c<0)continue;
 if(!first)cout<<",";
 first=false;int id=l.cargo[c];cout<<"["<<j<<","<<c<<","<<id;
 if(id>=0){auto &s=l.samples[id];cout<<","<<routes[s.route]<<","<<s.step<<","<<s.laps;}
 cout<<"]";}
 cout<<"]]";}
 cout<<"]";}
 cout<<"]";
}
