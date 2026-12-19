#pragma once
#include "v11.hpp"
namespace live {
using std::vector;
struct Controller {
  feedback::Controller origin;
  int alarm=-1, label=-1, next=0;
  int units=8, missing=0, clean=0, streak=0;
  bool active=false;
  double ratio=-1,share=-1;
  std::string reason="baseline";
  double factor(int k) const {
    if (k!=next) throw std::logic_error("rate request out of order");
    return units/8.;
  }
  void observe(int k,const vector<double>& ms,double n,const std::string& pol,int report,unsigned attempts){
    if(next++!=k)throw std::logic_error("window order");
    const bool legacy=pol=="fixed" || pol=="d100" || pol=="deep";
    if(!legacy && pol!="track" && pol!="hard" && pol!="simple" && pol!="fast" && pol!="relaxed")
      throw std::invalid_argument("policy");
    origin.observe(k,ms,n,legacy?pol:"fixed",report,attempts);
    alarm=origin.alarm; ratio=origin.ratio; share=origin.share;
    if(legacy){
      units=int(8*origin.factor(k+1));
      reason=(units==8?"base":"pulse");return;
    }
    if(k<3)return;
    int budget=pol=="fast"?50:(pol=="relaxed"?200:100);
    bool have=report>=0 && attempts>0 && unsigned(report)<=attempts;
    streak=ratio>feedback::trigger ? streak+1:0;
    if (!have || ratio<0){
      clean=0; ++missing;
      if (missing>=2){units=std::min(units,6);active=true;reason="fallback";}
      else reason="wait";
      return;
    }
    missing=0;
    if(!active && streak<2){reason="watch";return;}
    bool entry=!active;
    active=true;
    bool deficit=100ULL*unsigned(report)<95ULL*attempts;
    bool late=feedback::mid(ms)>budget;
    if(pol=="simple")late=ratio>feedback::trigger;
    if(deficit || late || (entry && pol=="hard")){
      clean=0;
      int ceiling=(pol=="hard" || (pol=="simple"?deficit:(deficit && late)))?4:6;
      units=std::min(units,ceiling);
      reason=ceiling==4?"cap50":"cap75";
    } else {
      ++clean;reason="settle";
      if(clean>=2 && units<8){++units;reason="raise";}
    }
    if(units==8){active=false;streak=clean=0;}
  }
};
}
