// Wallet-level pool. Reuse the journal's exact prize scale, targets and raise checks.
#define main journal_scan_main
#include "scan.cpp"
#undef main
using Word=uint32_t;
using Key=pair<Amount,int>;
const int imask=(1<<24)-1;
vector<int> settled;
Signs signs;
string chain;
string digits(Amount z){
    if(z<0)return "-"+digits(-z);
    string s;
    do{s.push_back('0'+z%10);z/=10;}while(z);
    reverse(s.begin(),s.end());
    return s;
}
struct Track {
    List path;
    int start,last,mask=7,match=0;
    Amount net=0,usd=0,stake=0;
    explicit Track(int j):start(j),last(j){}
    Amount goal(int k)const {
        return target(k,dataSet[path.front()].prize,dataSet[path.back()].prize,signs[path.back()]);
    }
    void append(int i,int j){
        auto &w=dataSet[i];
        path.push_back(i);last=j;
        net+=w.net;
        usd+=Amount(w.net)*w.price;
        stake+=Amount(w.b)*w.price;
    }
    int eligible(int &unclear)const{
        int flags=0;
        if(path.size()<2)return 0;
        for(int k=1;k<=3;k++){
            int bit=1<<(k-1);
            if(!(mask&bit)) continue;
            Run r{path,signs,0,int(path.size()),k};
            Verdict v=assess(r);
            if(v==Keep)flags|=bit;
            if(v==Limit||v==Ambiguous)unclear|=bit;
        }
        return flags;
    }
};
struct Totals {
    L counts[4]{},steps=0,owners=0,openOwners=0,raisedUnknown=0;
    L local=0,localOpen=0,lastOwner=-1;
    long double equalOpen=0;
    void flush(){
        if(local){owners++;openOwners+=localOpen>0;equalOpen+=(long double)localOpen/local;}
        local=localOpen=0;
    }
    void record(L actor,int state,int length){
        if(actor!=lastOwner){flush();lastOwner=actor;}
        counts[state]++;steps+=length;
        if(state!=3){local++;localOpen+=(state==2);}
    }
    void write(ostream& out,int seed,int k){
        flush();
        out<<chain<<','<<seed<<','<<k;
        for(auto n:counts)out<<','<<n;
        out<<','<<steps<<','<<owners<<','<<openOwners<<','<<setprecision(14)
           <<100*equalOpen/owners<<','<<raisedUnknown<<'\n';
    }
};
struct Endpoint {int start,last,flags;};
struct Opening {int pos,flags;};
struct Engine {
    int seed;
    vector<Word> order;
    vector<Track> pool;
    set<Key> keys;
    List hits,played;
    vector<Endpoint> ends;
    vector<Opening> openings;
    Totals counts[4];
    L valid=0,skips=0,shared=0,joins=0,peak=0,singleWins=0,singleTies=0,started=0,parallel=0;
    ofstream traces,open,steps;
    int idx(int j)const{return order[j]&imask;}
    const W& wager(int j)const{return dataSet[idx(j)];}
    L id(int j)const{return j<0?-1:wager(j).id;}
    void readOrder(){
        string file="../orders/"+chain+to_string(seed)+".bin";
        ifstream f(file,ios::binary);
        order.resize(dataSet.size());
        require(bool(f.read((char*)order.data(),order.size()*sizeof(Word)))&&f.peek()==EOF,"order file");
    }
    void index(int p,bool add){
        Track &s=pool[p];
        for(int k=1;k<=3;k++){
            if(!(s.mask&(1<<(k-1))))continue;
            Key key{s.goal(k),p*4+k};
            if(add)keys.insert(key);
            else require(keys.erase(key)==1,"stale index");
        }
    }
    void candidates(Amount value){
        hits.clear();
        // 95*expected <= 100*observed <= 105*expected, with integer endpoints.
        if(keys.empty())return;
        auto it=keys.lower_bound({(100*value+104)/105,0});
        for(;it!=keys.end() && 95*it->first<=100*value;++it){
            int p=it->second/4,rule=it->second%4;
            if(!pool[p].match)hits.push_back(p);
            pool[p].match|=1<<(rule-1);
        }
    }
    void close(Track &s,int state){
        int uncertain=0,flags=s.eligible(uncertain);
        auto actor=wager(s.start).actor;
        counts[0].record(actor,state,s.path.size());
        for(int k=1;k<=3;k++){
            int bit=1<<(k-1);
            if(flags&bit)counts[k].record(actor,state,s.path.size());
            counts[k].raisedUnknown+=(uncertain&bit)!=0;
        }
        if(flags)openings.push_back({s.start,flags});
        if(flags && state==2)ends.push_back({s.start,s.last,flags});
        if(!seed){
            traces<<actor<<','<<id(s.start)<<','<<id(s.last)<<','<<s.path.size()<<','<<flags<<','<<s.mask
                  <<','<<uncertain<<','<<state<<','<<digits(s.net)<<','<<digits(s.usd)<<','<<digits(s.stake)<<'\n';
            for(int i:s.path)steps<<id(s.start)<<','<<dataSet[i].id<<'\n';
        }
        s.mask=0;
    }
    void interrupt(int state){
        for(auto &s:pool)if(s.mask)close(s,state);
        pool.clear();keys.clear();
    }
    void extend(int p,int j){
        auto &s=pool[p];
        require(s.net<0 && (s.mask&s.match)==s.match && s.match,"invalid continuation");
        index(p,false);
        s.mask=s.match;s.match=0;
        s.append(idx(j),j);
        if(s.net>=0)close(s,s.net>0?0:1);
        else index(p,true);
    }
    void start(int j){
        started++;
        if(wager(j).net>=0){
            singleWins+=wager(j).net>0;singleTies+=wager(j).net==0;
            if(seed){counts[0].record(wager(j).actor,wager(j).net>0?0:1,1);return;}
            Track s(j);s.append(idx(j),j);close(s,s.net>0?0:1);return;
        }
        if(!keys.empty())parallel++;
        pool.emplace_back(j);
        pool.back().append(idx(j),j);
        index(int(pool.size())-1,true);
    }
    void visit(int j){
        auto &w=wager(j);
        if(w.bets)played.push_back(j);
        if(!w.ok||!w.prize){skips++;interrupt(3);return;}
        valid++;
        candidates(w.prize);
        if(hits.empty()){start(j);return;}
        joins+=hits.size();shared+=hits.size()>1;
        peak=max(peak,L(hits.size()));
        for(int p:hits)extend(p,j);
    }
    void follow(){
        if(ends.empty())return;
        sort(openings.begin(),openings.end(),[](auto a,auto b){return a.pos<b.pos;});
        for(auto e:ends){
            int h=settled[idx(e.last)];
            auto next=upper_bound(played.begin(),played.end(),e.last);
            auto first=next;
            if(h>=0)first=upper_bound(next,played.end(),h,[this](int block,int j){return block<wager(j).h;});
            auto op=upper_bound(openings.begin(),openings.end(),e.last,[](int j,Opening x){return j<x.pos;});
            open<<seed<<','<<id(e.start)<<','<<id(e.last)<<','<<e.flags<<','
                <<(next==played.end()?-1:id(*next))<<','<<(h<0||first==played.end()?-1:id(*first))<<','
                <<(op==openings.end()?-1:id(op->pos))<<','<<(op==openings.end()?0:op->flags)<<'\n';
        }
    }
    void run(int number){
        seed=number;readOrder();
        string prefix="orders/"+chain+to_string(seed);
        open.open(prefix+".open");
        if(!seed){traces.open(chain+".tracks");steps.open(chain+".steps");}
        for(int i=0,n=order.size();i<n;){
            auto actor=wager(i).actor;
            played.clear();ends.clear();openings.clear();
            do{visit(i++);}while(i<n && wager(i).actor==actor);
            interrupt(2);
            follow();
        }
        open.close();require(bool(open),"open write");
        if(!seed){traces.close();steps.close();require(traces&&steps,"record write");}
        ofstream sums(prefix+".states"),audit(prefix+".audit");
        for(int k=0;k<=3;k++)counts[k].write(sums,seed,k);
        audit<<chain<<','<<seed<<','<<valid<<','<<skips<<','<<started<<','<<parallel<<','<<singleWins
             <<','<<singleTies<<','<<shared<<','<<peak<<','<<counts[0].steps<<'\n';
        require(started+joins==counts[0].steps && valid+skips==L(dataSet.size()),"reconciliation");
        sums.close();audit.close();require(sums&&audit,"summary write");
    }
};
void readSettlements(){
    settled.assign(dataSet.size(),-2);
    ifstream in("heights.txt");string c;int id,h;
    while(in>>c>>id>>h)if(c==chain)settled.at(byID.at(id))=h;
    require(in.eof()&&count(settled.begin(),settled.end(),-2)==0,"missing record");
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    require(argc==2 || argc==3,"Usage: pool BTC|BCH [seed]");
    chain=argv[1];
    dataSet.reserve(chain=="BTC"?5293205:1800084);
    load("../"+chain);
    signs=original();
    readSettlements();
    if(argc==3){
        int seed=stoi(argv[2]);
        require(seed>=-2 && seed<=200,"seed");
        Engine engine;
        engine.run(seed);
        return 0;
    }
    int finished=0;
    #pragma omp parallel for schedule(dynamic)
    for(int task=0;task<203;task++){
        int seed=task<=200?task:200-task;
        Engine engine;engine.run(seed);
        #pragma omp critical
        {
            finished++;
            if(seed==0||finished%10==0||finished==203)cout<<chain<<" "<<finished<<" orders, just wrote "<<seed<<endl;
        }
    }
}
