#pragma once
#include <algorithm>
#include <stdexcept>
#include <string>
#include <vector>
namespace feedback {
using std::vector;
inline double mid(vector<double> x) {
  if (x.empty()) throw std::logic_error("empty median");
  std::sort(x.begin(),x.end());
  return (x[(x.size()-1)/2]+x[x.size()/2])/2;
}
constexpr double trigger=1.4032578298773737, R=19.476620148703955, N=.22566927429768033;
struct Controller {
  vector<double> base;
  int alarm=-1, streak=0, next=0;
  bool cut=false;
  double pulse=1.;
  // -1 denotes unavailable. The state receives only information delivered to the source.
  double ratio=-1, share=-1;
  int label=-1;
  double factor(int k) const {return (cut && k>alarm && k<=alarm+2) ? pulse : 1.;}
  void observe(int k, const vector<double>& ms, double n, const std::string& policy, int report=-1, unsigned attempts=0) {
    if (next++!=k) throw std::logic_error("noncausal window order");
    const bool adaptive = policy=="d50" || policy=="d100" || policy=="d200";
    if (!adaptive && policy!="deep" && policy!="fixed" && policy!="blind" && policy!="relative" && policy!="joint" && policy!="nack")
      throw std::invalid_argument("unknown policy");
    share=n; ratio=-1;
    if(k<3) {base.insert(base.end(),ms.begin(),ms.end()); return;}
    if(ms.size()>=3 && base.size()>=9 && mid(base)>0) ratio=mid(ms)/mid(base);
    if(alarm>=0) return;
    streak=(ratio>trigger)?streak+1:0;
    if(streak<2) return;
    alarm=k;
    if (adaptive || policy=="deep") {
      if (policy=="deep") pulse=.50;
      else if (report<0 || attempts==0 || unsigned(report)>attempts) pulse=.75;
      else {
        const int deadline=(policy=="d50")?50:((policy=="d100")?100:200);
        const int risk=(mid(ms)>deadline) + (100ULL*unsigned(report)<95ULL*attempts);
        pulse=1.-.25*risk;
      }
      cut=pulse<1.;
      return;
    }
    label=(ratio>R);
    if (n>=0 && policy=="joint") label=(ratio/R+n/N>2.);
    if (n>=0 && policy=="nack") label=(n>N);
    if (policy=="fixed" || policy=="blind") label=-1;
    cut=policy=="blind" || label==0;
    pulse=cut?.75:1.;
  }
};
}
