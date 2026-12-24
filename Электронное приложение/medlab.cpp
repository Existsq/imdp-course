// SimVitro — модель кольца и боксов. Единица времени — минута. C++17.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr int slots=48;
constexpr double day=1440;
const int rate[24]={119,107,100,113,123,116,107,121,131,152,171,191,200,178,171,152,134,147,165,155,149,134,119,116};
const string routes[9]={"1245","345","1234","432","251","4523","1534","531","245"};
const int weights[9]={9,13,15,12,7,11,14,6,13};
const double work[6]={0,.77,.85,1.03,1.24,1.7};
const double upkeep[6]={0,14,0,9,15,16}, repair[6]={0,11,0,7,14,13};
struct Rng {
    mt19937_64 gen;
    explicit Rng(unsigned long long seed):gen(seed){}
    double unit(){return (double(gen()>>11)+.5)/9007199254740992.;}
    double expmean(double mean){return -mean*log(unit());}
    double triangular(double a,double m,double b){
        double u=unit();
        return u<(m-a)/(b-a)?a+sqrt(u*(b-a)*(m-a)):b-sqrt((1-u)*(b-a)*(b-m));
    }
};
// Псевдослучайный контроль результата закрепляется за пробой, этапом и попыткой.
double quality(int seed,int sample,int stage,int attempt){
    uint64_t z=(uint64_t(seed)<<40)^(uint64_t(sample)<<12)^(uint64_t(stage)<<8)^uint64_t(attempt);
    z+=0x9e3779b97f4a7c15ULL;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;return double((z^(z>>31))>>11)/9007199254740992.;
}
struct Sample {double arrival, loaded=-1, finish=-1;int route, step=0, attempt=0, laps=0;};
struct Event {double time;int kind, box, device, carrier;long long seq;};
struct Earlier {bool operator()(const Event&a,const Event&b)const{
    return a.time!=b.time?a.time>b.time:a.seq>b.seq;
}};
enum {Prepared, LoaderDone, TestDone, Due, Available};
struct Device {
    bool busy=false,down=false,due=false;int count=0;Rng rng;
    explicit Device(int seed):rng(seed){}
};
struct Gate {int coordinate,box; bool exit;};
struct Lab {
    string cfg;int holders,seed,warm,measure; double reject,load,prep;
    Rng rng_arr,rng_route,rng_loader;
    vector<Sample> samples;
    vector<int> cargo;array<int,slots> ring;
    array<deque<int>,6> waiting,output;deque<int> prepared;
    array<vector<Device>,6> devices;
    array<vector<Gate>,5> gates;
    priority_queue<Event,vector<Event>,Earlier> events;
    long long seq=0;int loader=-1,loader_pending=-1,loader_inside=0;
    int peak_wait=0,peak_ready=0,total_measured=0,done_measured=0;
    double now=0;
    Lab(string config,int h,int s,int w,int days,double q,double demand,double preparation):
        cfg(config),holders(h),seed(s),warm(w),measure(days),reject(q),load(demand),prep(preparation),
        rng_arr(s),rng_route(s+210000),rng_loader(s+310000),cargo(h,-1){
        ring.fill(-1);
        for(int i=0;i<h;i++)ring[i*slots/h]=i;
        for(int b=0;b<=5;b++){
            // 1/12 м на единицу координаты. Замыкающий промежуток 1,5 м.
            for(int e=0;e<=1;e++){int x=b*42+12*e;gates[x%5].push_back({x,b,bool(e)});}
            if(b)for(int j=0;j<cfg[b-1]-'0';j++){
                devices[b].emplace_back(s+510000+173*b+19*j);
                if(b!=2)schedule(devices[b][j].rng.expmean(60*upkeep[b]),Due,b,j,-1);
            }
        }
        // Продолжающийся входной поток также во время наблюдения за завершением когорты.
        for(int hour=0;hour<(w+days+3)*24;hour++){
            double t=60.*hour;
            while((t+=rng_arr.expmean(60./(rate[hour%24]*load)))<60.*(hour+1)){
                double u=100*rng_route.unit();int route=0;
                while(route<8 && u>=weights[route])u-=weights[route++];
                int id=int(samples.size());samples.push_back({t,-1,-1,route});
                if(in_cohort(t))total_measured++;
                schedule(t+prep,Prepared,0,0,id);
            }
        }
    }
    bool in_cohort(double t)const{return t>=warm*day && t<(warm+measure)*day;}
    void schedule(double t,int k,int b,int j,int c){events.push({t,k,b,j,c,seq++});}
    void start_box(int b){
        for(int j=0;j<int(devices[b].size())&&!waiting[b].empty();j++){
            auto &d=devices[b][j];if(d.busy||d.down||d.due)continue;
            int c=waiting[b].front();waiting[b].pop_front();d.busy=true;
            schedule(now+work[b],TestDone,b,j,c);
        }
    }
    void clean_device(int b,int j){
        auto &d=devices[b][j];d.down=true;d.due=false;d.count=0;
        double duration=b==2?d.rng.triangular(5,6,10):d.rng.expmean(repair[b]);
        schedule(now+duration,Available,b,j,-1);
    }
    void start_loader(){
        if(loader>=0 || waiting[0].empty())return;
        loader=waiting[0].front();waiting[0].pop_front();
        loader_pending=-1;
        if(!prepared.empty()){loader_pending=prepared.front();prepared.pop_front();}
        double cycle=rng_loader.triangular(.18,.23,.45);
        // Пустой держатель без подготовленного образца проходит без операции.
        schedule(now+((cargo[loader]<0&&loader_pending<0)?0.:cycle),LoaderDone,0,0,loader);
    }
    void process(const Event&e){
        int b=e.box,j=e.device,c=e.carrier;
        if(e.kind==Prepared){prepared.push_back(c);return;}
        if(e.kind==LoaderDone){
            if(cargo[c]>=0){
                auto &s=samples[cargo[c]];
                if(s.step!=int(routes[s.route].size())||s.finish>=0)throw logic_error("Premature release");
                s.finish=now;if(in_cohort(s.arrival))done_measured++;
            }
            cargo[c]=loader_pending;
            if(loader_pending>=0)samples[loader_pending].loaded=now;
            output[0].push_back(c);loader=-1;start_loader();return;
        }
        auto &d=devices[b][j];
        if(e.kind==TestDone){
            auto &s=samples[cargo[c]];d.busy=false;d.count++;
            if(routes[s.route].at(s.step)-'0'!=b)throw logic_error("Wrong destination");
            if(quality(seed,cargo[c],s.step,s.attempt)<reject)s.attempt++;
            else {s.step++;s.attempt=0;}
            output[b].push_back(c);
            if(d.due||(b==2 && d.count==300))clean_device(b,j);
        }else if(e.kind==Due){
            if(d.busy)d.due=true;else clean_device(b,j);
        }else if(e.kind==Available){
            d.down=false;
            if(b!=2)schedule(now+d.rng.expmean(60*upkeep[b]),Due,b,j,-1);
        }
        start_box(b);
    }
    void gate(const Gate&g,int slot){
        int b=g.box,c=ring[slot];
        if(g.exit){
            if(c<0&&!output[b].empty()){
                ring[slot]=output[b].front();output[b].pop_front();
                if(b==0)loader_inside--;
            }
            return;
        }
        if(c<0)return;
        int target=0;
        if(cargo[c]>=0){auto &s=samples[cargo[c]];
            if(s.step<int(routes[s.route].size()))target=routes[s.route][s.step]-'0';}
        if(target!=b)return;
        if((b==0&&loader_inside==5)||(b>0&&waiting[b].size()==3)){
            if(cargo[c]>=0)samples[cargo[c]].laps++;
            return;
        }
        ring[slot]=-1;waiting[b].push_back(c);
        if(b==0){loader_inside++;start_loader();}else start_box(b);
        if(b>0)peak_wait=max(peak_wait,int(waiting[b].size()));
    }
    void run(){
        const int stop=(warm+measure+3)*1440*180;
        for(int tick=0;tick<stop;tick++){
            double time=tick/180.;
            while(!events.empty()&&events.top().time<=time){auto e=events.top();events.pop();now=e.time;process(e);}
            now=time;
            for(const auto &g:gates[tick%5]){
                int relative=(g.coordinate-tick)/5;
                gate(g,(relative%slots+slots)%slots);
            }
            if(tick%180==0&&in_cohort(now))peak_ready=max(peak_ready,int(prepared.size()));
            if(now>=(warm+measure)*day && done_measured==total_measured)break;
        }
        if(done_measured!=total_measured||peak_wait>3)throw logic_error("Cohort or queue invariant");
        vector<int> occurrences(holders,0);
        auto mark=[&](int c){if(c>=0)occurrences.at(c)++;};
        for(int c:ring)mark(c);
        for(int b=0;b<6;b++){for(int c:waiting[b])mark(c);for(int c:output[b])mark(c);}
        mark(loader);
        auto pending=events;while(!pending.empty()){auto e=pending.top();pending.pop();if(e.kind==TestDone)mark(e.carrier);}
        if(!all_of(occurrences.begin(),occurrences.end(),[](int n){return n==1;}))throw logic_error("Lost carrier");
    }
};
double pct(vector<double> x,double p){sort(x.begin(),x.end());return x.at(size_t(ceil(p*x.size())-1));}
void self_test(){
    // Одна проба, один держатель, нет отказов и повторов: полный порядок 5–3–1.
    Lab unit("11111",1,7604,0,1,0.,1.,5.);
    unit.events={};unit.samples={{0,-1,-1,7}};unit.total_measured=1;
    unit.schedule(5.,Prepared,0,0,0);unit.run();
    auto &s=unit.samples[0];
    if(s.step!=3||s.laps!=0||s.finish<s.loaded+work[5]+work[3]+work[1]||s.loaded<5.)
        throw logic_error("Isolated route test");
    // Удержание ресурса во время обслуживания и отсутствие преждевременной выгрузки.
    Lab dense("33333",48,44027,1,1,.03,1.,5.);
    dense.run();
    for(const auto &job:dense.samples)if(dense.in_cohort(job.arrival)){
        if(job.loaded<job.arrival+5.||job.finish<job.loaded||job.step!=int(routes[job.route].size()))
            throw logic_error("Time/order check");
    }
    cout<<"OK: cycle 80 s, isolated route 5-3-1, dense ring, all measured orders unloaded, holders conserved.\n";
}
void isolated_experiment(){
    cout<<"seed,loaded_to_unloaded,arrival_to_unloaded\n";
    for(int i=0;i<200;i++){
        Lab lab("11111",1,61000+i,0,1,0.,.01,5.);
        lab.events={};lab.samples={{0,-1,-1,7}};lab.total_measured=1;
        lab.schedule(5.,Prepared,0,0,0);lab.run();
        const auto &s=lab.samples[0];
        cout<<61000+i<<','<<setprecision(12)<<s.finish-s.loaded<<','<<s.finish<<'\n';
    }
}
int main(int argc,char**argv){
    try{
        if(argc==2 && string(argv[1])=="--control"){isolated_experiment();return 0;}
        if(argc==2 && string(argv[1])=="--check"){self_test();return 0;}
        if(argc<8 || argc>10){cerr<<"medlab CONFIG HOLDERS SEED WARM_DAYS MEASURE_DAYS REJECT DEMAND [TRACE.csv] [PREP_MIN]\n";return 2;}
        string cfg=argv[1];int h=stoi(argv[2]),seed=stoi(argv[3]),warm=stoi(argv[4]),measure=stoi(argv[5]);double q=stod(argv[6]),demand=stod(argv[7]),prep=argc==10?stod(argv[9]):5.;
        if(cfg.size()!=5||cfg.find_first_not_of("123")!=string::npos||h<1||h>48||warm<0||measure<1||q<0||q>=1||demand<=0||prep<0)throw invalid_argument("Invalid parameters");
        Lab lab(cfg,h,seed,warm,measure,q,demand,prep);lab.run();
        ofstream trace;if(argc>=9&&string(argv[8])!="-"){trace.open(argv[8]);if(!trace)throw runtime_error("Cannot open trace");trace<<"id,arrival_min,route,loaded_min,unloaded_min,turnaround_min,denied_entries\n";}
        vector<double> t;double sum=0,loading=0,laps=0;int late=0,peak_n=0,peak_late=0;
        for(int i=0;i<int(lab.samples.size());i++){auto &s=lab.samples[i];if(!lab.in_cohort(s.arrival))continue;
            double tat=s.finish-s.arrival;t.push_back(tat);sum+=tat;late+=tat>60;loading+=s.loaded-s.arrival;laps+=s.laps;
            if(int(s.arrival/60)%24==12){peak_n++;peak_late+=tat>60;}
            if(trace.is_open())trace<<setprecision(12)<<i<<','<<s.arrival<<','<<routes[s.route]<<','<<s.loaded<<','<<s.finish<<','<<tat<<','<<s.laps<<'\n';
        }
        if(t.empty())throw logic_error("Empty cohort");
        cout<<setprecision(12)<<cfg<<','<<h<<','<<seed<<','<<warm<<','<<measure<<','<<q<<','<<demand<<','<<t.size()<<','<<late<<','<<100.*(1.-double(late)/t.size())<<','<<sum/t.size()<<','<<pct(t,.95)<<','<<pct(t,.99)<<','<<*max_element(t.begin(),t.end())<<','<<loading/t.size()<<','<<laps/t.size()<<','<<peak_n<<','<<peak_late<<','<<lab.peak_ready<<'\n';
    }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}
}
