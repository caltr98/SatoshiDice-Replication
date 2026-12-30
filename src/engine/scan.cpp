#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
using L=long long;
using Amount=__int128;
using Mask=uint64_t;
using List=vector<int>;
using Signs=vector<int8_t>;
struct W {
    L actor,h,pos,id,b,net,price,bets,ok,regime,order[3];
    Amount prize=0;
    int firstGame=0,lastGame=0;
};
vector<W> dataSet;
vector<List> prevs,outs;
List byID;
void require(bool ok,const char* why){
    if(!ok) throw runtime_error(why);
}
Amount readPrize(const string& digits){
    Amount value=0;
    require(!digits.empty() && digits.size()<=30 && digits.find_first_not_of("0123456789")==string::npos,"gross prize");
    for(char c:digits)value=10*value+(c-'0');
    return value;
}
istream& operator>>(istream& in,W& w){
    double bets;
    in>>w.actor>>w.h>>w.pos>>w.id>>w.b>>w.net>>w.price>>bets>>w.ok;
    string digits;
    if(in>>w.regime>>w.order[0]>>w.order[1]>>w.order[2]>>digits){w.bets=bets;w.prize=readPrize(digits);}
    return in;
}
void add(const W& w){
    if(w.id>=L(byID.size())) byID.resize(w.id+1,-1);
    require(byID[w.id]==-1 && (!w.ok||w.b>0),"input");
    byID[w.id]=dataSet.size();
    dataSet.push_back(w);
}
void edge(int i,int j){
    auto &a=dataSet.at(i),&b=dataSet.at(j);
    require(a.actor==b.actor&&a.h==b.h,"dependency");
    for(int k=0;k<3;k++) require(a.order[k]<b.order[k],"precedence");
    prevs[j].push_back(i);
    outs[i].push_back(j);
}
void readEdges(string c){
    prevs.resize(dataSet.size());
    outs.resize(dataSet.size());
    ifstream f(c+".edges"); int x,y;
    while(f>>x>>y) edge(byID.at(x),byID.at(y));
    require(f.eof(),"invalid edges");
}
void load(string c){
    ifstream f(c+".txt"); W w;
    while(f>>w) add(w);
    require(f.eof()&&!dataSet.empty(),"invalid wagers");
    readEdges(c);
}
Amount target(int rule,Amount opening,Amount prior,int outcome){
    if(rule==1 || outcome==0) return prior;
    if(rule==2) return outcome<0 ? 2*prior : opening;
    return outcome<0 ? prior+opening : max(opening,prior-opening);
}
bool fits(Amount observed,Amount expected){
    return 95*expected<=100*observed && 100*observed<=105*expected;
}
struct Run {
    const List& order;
    const Signs& sign;
    int start,end,rule;
    int index(int j)const{return order[start+j];}
    const W& at(int j)const{return dataSet[index(j)];}
    int y(int j)const{return sign[index(j)];}
    int length()const{return end-start;}
    Amount value(int j)const{return at(j).prize;}
    bool up(int p,int j)const{return y(p)<0 && value(j)>value(p);}
    bool match(int f,int p,int j)const{
        return value(j)>0 && fits(value(j),target(rule,value(f),value(p),y(p)));
    }
    bool more()const{
        if(end>=int(order.size()))return false;
        auto& next=at(length());
        return next.actor==at(0).actor && next.ok && match(0,length()-1,length());
    }
};
enum Verdict {NoRaise,Keep,Ambiguous,Limit};
struct Search{
    const Run& run;
    bool reference;
    Mask need[63]{};
    set<tuple<Mask,int,int,bool>> seen;
    bool limited=false;
    void dependencies(int i){
        for(int p:prevs[run.index(i)])
            for(int j=0;j<i;j++)
                if(run.index(j)==p) need[i]|=Mask(1)<<j;
    }
    bool take(Mask left,int f,int p,int j,bool raised){
        if(left&need[j])return false;
        if(p>=0 && !run.match(f,p,j))return false;
        raised|=p>=0 && run.up(p,j);
        if(reference && raised)return false;
        return visit(left^(Mask(1)<<j),p<0?j:f,j,raised);
    }
    bool choose(Mask left,int f,int p,bool raised){
        L h=run.at(__builtin_ctzll(left)).h;
        for(Mask m=left;m && run.at(__builtin_ctzll(m)).h==h;m&=m-1)
            if(take(left,f,p,__builtin_ctzll(m),raised))return true;
        return false;
    }
    bool visit(Mask left,int f,int p,bool raised){
        if(!left)return raised!=reference;
        if(seen.size()>=1000000){limited=true;return true;}
        if(!seen.emplace(left,f,p,raised).second)return false;
        return choose(left,f,p,raised);
    }
    Verdict solve(){
        for(int i=0;i<run.length();++i)dependencies(i);
        if(!visit((Mask(1)<<run.length())-1,-1,-1,false))return reference?Keep:NoRaise;
        return limited?Limit:Ambiguous;
    }
};
struct Facts{
    Amount low=Amount(1)<<120,high=0;
    int loss=0;
    bool variable=false,raised=false,earlyLoss=false;
    void sizes(Amount stake){
        low=min(low,stake);
        high=max(high,stake);
    }
    void addStep(const Run& r,int j){
        sizes(r.value(j));
        loss+=r.y(j)<0;
        earlyLoss|=r.y(j)<0 && r.at(j).h<r.at(r.length()-1).h;
        variable|=j && r.at(j-1).h==r.at(j).h;
        raised|=j && r.up(j-1,j);
    }
    Verdict classify(const Run& r){
        if(!variable || !loss || low==high)return raised?Keep:NoRaise;
        if((loss>1 || earlyLoss) && (r.rule==2 || high<19*low))return Keep;
        if(r.length()>63)return Limit;
        return Search{r,raised,{}, {},false}.solve();
    }
};
Verdict assess(const Run& r){
    if(r.rule==1)return Keep;
    Facts facts;
    for(int j=0;j<r.length();++j)facts.addStep(r,j);
    return facts.classify(r);
}
struct Count{
    L n[4]{},steps=0;
    void save(const Run& r,Verdict v){
        ++n[v];
        if(v==Keep)steps+=r.length();
    }
};
void writeSteps(ostream& out,const Run& r){
    for(int j=0;j<r.length();j++)
        out<<r.rule<<','<<r.at(0).id<<','<<j+1<<','<<r.at(j).id<<','<<r.start+j<<'\n';
}
void finish(const Run& r,Count& cnt,ostream* out){
    if(r.length()<2)return;
    Verdict v=assess(r);
    cnt.save(r,v);
    if(out && v==Keep)writeSteps(*out,r);
}
void advance(Run& r,Count& cnt,ostream* out){
    r.end=r.start+1;
    if(r.at(0).ok && r.value(0)>0){
        while(r.more())++r.end;
        finish(r,cnt,out);
    }
    r.start=r.end;
}
Count scan(const List& order,const Signs& sign,int rule,ostream* out=nullptr){
    Run r{order,sign,0,0,rule};
    Count cnt;
    while(r.start<int(order.size()))advance(r,cnt,out);
    return cnt;
}

Signs original(){
    Signs s;
    for(const W& w:dataSet)s.push_back((w.net>0)-(w.net<0));
    return s;
}
List sequence(int k){
    List v(dataSet.size());
    iota(v.begin(),v.end(),0);
    auto key=[&](int i){return make_pair(dataSet[i].actor,dataSet[i].order[k]);};
    if(k)sort(v.begin(),v.end(),[&](int i,int j){return key(i)<key(j);});
    return v;
}
void checkPair(const W& a,const W& b,int k){
    if(a.actor==b.actor)require(a.h<=b.h && a.order[k]+1==b.order[k],"sequence gap");
    else require(a.actor<b.actor,"actor order");
}
void counts(ostream& o,int rule,Count z){
    o<<rule;
    for(auto x:z.n)o<<','<<x;
    o<<','<<z.steps<<'\n';
}
void report(string name,const List& order){
    ofstream s(name+".csv"),f("out/"+name+"-flow.csv");
    f<<"rule,no_raise,retained,ambiguous,limited,wagers\n";
    Signs y=original();
    for(int rule:{1,2,3})counts(f,rule,scan(order,y,rule,&s));
    require(bool(f)&&bool(s),"output");
}
void analyze(string c,int k){
    auto order=sequence(k);
    for(size_t j=1;j<order.size();j++) checkPair(dataSet[order[j-1]],dataSet[order[j]],k);
    report(c+to_string(k),order);
}
uint64_t sampleIndex(mt19937_64& rng,uint64_t n){
    uint64_t k=rng();
    while(k<(-n)%n)k=rng();
    return k%n;
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    require(argc==2,"Usage: scan BTC|BCH");
    string c=argv[1];
    load(c);
    #pragma omp parallel for schedule(dynamic)
    for(int k=0;k<3;k++)analyze(c,k);
    return 0;
}
