#include "decision.hpp"
#include <cassert>
#include <iostream>
using live::Controller;
void cycle(Controller& c,const std::string& policy,int ms,int reported){
  int k=c.next;
  assert(8*c.factor(k)==c.units);
  std::vector<double> v;
  if(ms>=0)v={double(ms),double(ms),double(ms)};
  c.observe(k,v,-1,policy,reported,100);
}
Controller base(std::string p){
  Controller c;
  for(int i=0;i<3;++i)cycle(c,p,10,100);
  return c;
}
void test(std::string p,int m,int report,int expected){
  auto c=base(p);
  cycle(c,p,m,report);assert(c.units==8);
  cycle(c,p,m,report);assert(c.units==expected && c.alarm==4);
}
int main(){
  test("track",100,95,8);test("track",101,95,6);
  test("track",100,94,6);test("track",101,94,4);
  test("hard",25,98,4);test("simple",25,98,6);
  test("fixed",500,0,8); test("fast",80,93,4);test("relaxed",150,100,8);
  test("d100",150,100,6);test("deep",150,100,4);
  auto c=base("track");
  for(int k=0;k<2;k++)cycle(c,"track",300,70);
  for(int t:{4,5,6,7,8}){cycle(c,"track",10,100);assert(c.units==t);}
  assert(!c.active);
  for(int k=0;k<2;k++)cycle(c,"track",250,2);
  assert(c.units==4);
  for(int k=0;k<2;k++)cycle(c,"track",-1,-1);
  assert(c.units==4 && c.reason=="fallback");
  auto b=base("track");
  cycle(b,"track",10,-1);assert(b.units==8);
  cycle(b,"track",10,-1);assert(b.units==6 && b.alarm<0);
  for(int k=0;k<3;k++)cycle(b,"track",10,100);
  assert(b.units==8);
  bool caught=false;try{b.factor(99);}catch(...){caught=true;}assert(caught);
  std::cout<<"C++ checks passed\n";
}
