#include "c11_mechanism.hpp"
int main() {
    int n=0; auto check=[&](bool ok){if(!ok) throw std::runtime_error("fixture "+std::to_string(n));++n;};
    Setting c{0,5,128,16,.85};
    auto probe=[&](int energy,int gt,int cost,int forced){Agent a{0,uint8_t(gt),energy,.5};c.overhead=cost;return forage(a,c,61960,0,0,forced);};
    auto s=probe(32,5,16,0);check(s.after==0 && s.hidden==-1);
    s=probe(33,5,16,0);check(s.after==1 && s.patch==-1);
    s=probe(69,5,16,0);check(s.site==-1 && s.patch>=0 && s.returns==1 && s.after==0);
    s=probe(70,5,16,0);check(s.site>=0 && s.patch>=0 && s.returns==1 && s.after==0);
    s=probe(64,5,16,0);check(s.site==-1 && s.patch==-1 && s.after==32);
    s=probe(70,5,16,1);check(s.got==1 && s.returns==4 && s.after==97);
    s=probe(70,2,16,1);auto z=probe(70,2,0,1);check(s.after==z.after && s.patch==z.patch && s.belief==z.belief);
    s=probe(70,5,0,1);check(s.after==z.after && s.patch==z.patch);
    check(inherit_b(2,stream(61961,mutation),0)==2);check(inherit_b(5,stream(61961,mutation),0)==5);
    check(inherit_b(2,stream(61962,mutation),1)==5);check(inherit_b(5,stream(61962,mutation),1)==2);
    c.q=.5;c.overhead=0;Agent a{0,2,384,.5},b{0,5,384,.5};auto x=forage(a,c,61963,0,0,-1),y=forage(b,c,61963,0,0,-1);
    check(x.patch==y.patch && x.after==y.after);check(std::abs(y.belief-.5)<1e-12);
    std::cout<<n<<" deterministic checks passed\n";
}
