#define main scan_main
#include "scan.cpp"
#undef main
using Word=uint32_t;
using Rows=vector<Word>;
constexpr Word indexMask=(1u<<24)-1;
Word mark(int rule,int kind){return Word(kind)<<(22+2*rule);}
struct Sampler{
    List pending,ready;
    mt19937_64 rng;
    explicit Sampler(int seed):pending(dataSet.size()),rng(seed){}
    void enable(int i){
        pending[i]=prevs[i].size();
        if(!pending[i])ready.push_back(i);
    }
    int take(){
        require(!ready.empty(),"cycle");
        size_t k=ready.size()==1?0:sampleIndex(rng,ready.size());
        int v=ready[k];ready[k]=ready.back();ready.pop_back();
        for(int j:outs[v])if(!--pending[j])ready.push_back(j);
        return v;
    }
    void block(List& seq,int a,int b){
        if(b==a+1)return;
        for(int i=a;i<b;++i)enable(i);
        for(int i=a;i<b;++i)seq[i]=take();
        require(ready.empty(),"block boundary");
    }
};
bool same(int a,int b){
    return dataSet[a].actor==dataSet[b].actor && dataSet[a].h==dataSet[b].h;
}
List shuffled(int seed){
    List v=sequence(0);
    Sampler walker(seed);
    for(int i=0,j;i<int(v.size());i=j){
        j=i+1;while(j<int(v.size()) && same(i,j))++j;
        walker.block(v,i,j);
    }
    return v;
}
List idOrder(){
    ifstream f("id-order.txt");
    List v;int id,k;
    while(f>>id>>k){require(k==int(v.size()),"game rank");v.push_back(byID.at(id));}
    require(v.size()==dataSet.size(),"incomplete game order");
    return v;
}
List construct(int seed){
    if(seed>0)return shuffled(seed);
    if(seed==-3)return idOrder();
    return sequence(-seed);
}
void validate(const List& seq){
    List rank(seq.size(),-1);
    for(int i=0;i<int(seq.size());i++){
        int id=seq[i];require(same(id,i)&&rank[id]<0,"wallet, height or duplicate");
        for(int j:prevs[id])require(rank[j]>=0,"precedence violation");
        rank[id]=i;
    }
}
void tag(Rows& rows,const Run& r){
    rows[r.start]|=mark(r.rule,1);
    for(int i=r.start+1;i<r.end;++i)rows[i]|=mark(r.rule,2);
}
void candidate(Run& r,Rows& rows,Count& cnt){
    if(r.length()<2)return;
    Verdict v=assess(r);
    cnt.save(r,v);
    if(v==Keep)tag(rows,r);
}
void nextRun(Run& r,Rows& rows,Count& cnt){
    r.end=r.start+1;
    if(r.at(0).ok && r.value(0)>0){
        while(r.more())++r.end;
        candidate(r,rows,cnt);
    }
    r.start=r.end;
}
Count classify(const List& seq,const Signs& y,int rule,Rows& rows){
    Run r{seq,y,0,0,rule};
    Count cnt;
    while(r.start<int(seq.size()))nextRun(r,rows,cnt);
    return cnt;
}
void save(const string& path,const Rows& rows){
    ofstream file(path,ios::binary);
    file.write(reinterpret_cast<const char*>(rows.data()),rows.size()*sizeof(Word));
    file.close(); require(bool(file),"cannot save order");
}
void sample(const string& c,int seed,const Signs& y){
    auto seq=construct(seed); validate(seq);
    Rows rows(seq.begin(),seq.end());
    string base="orders/"+c+to_string(seed);ofstream f(base+".csv");
    for(int r:{1,2,3})counts(f,r,classify(seq,y,r,rows));
    save(base+".bin",rows);
}
void all(const string& c,const Signs& y){
    int start=c=="BTC"?-2:-3;
    #pragma omp parallel for schedule(dynamic)
    for(int seed=start;seed<=200;++seed){
        sample(c,seed,y);
        #pragma omp critical
        cout<<c<<" finished "<<seed<<endl;
    }
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    require(argc==2 || argc==3,"Usage: orders BTC|BCH [seed]");
    string c=argv[1];load(c);
    require(dataSet.size()<=indexMask,"input size");
    if(argc==2)all(c,original());
    else{
        int seed=stoi(argv[2]);
        require(seed>=(c=="BCH"?-3:-2) && seed<=200,"seed");
        sample(c,seed,original());
    }
}
