from pathlib import Path
import random
import subprocess
import sys
import tempfile

from audit import REV

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dreamer import wz3grid

src = subprocess.check_output(["git", "-C", sys.argv[1], "show",
                               f"{REV}:werkkzeug3/werkkzeug.cpp"]).decode("latin1")
src=src[src.index('void WerkPage::Connect1()'):]
src=src[:src.index('      changed = (inc!=po->GetInputCount())')]
prefix="""
#include <vector>
#include <cassert>
#include <algorithm>
#include <iostream>
using sInt=int;
#define KK_MAXINPUT 256
#define sVERIFY assert
#define sSwap std::swap
struct WerkPage;
struct WerkOp {
 int PosX,PosY,Width,Hide,Bypass,id,Error=0;
 WerkPage* Page;
 std::vector<WerkOp*> inputs;
 WerkOp* GetInput(int i){return inputs.size()>i?inputs[i]:nullptr;}
};
struct List {
 std::vector<WerkOp*> ops;
 int GetCount(){return ops.size();}
 WerkOp* Get(int i){return ops[i];}
 void Swap(int i,int j){std::swap(ops[i],ops[j]);}
};
struct WerkPage { List* Ops; void Connect1(); };
"""
suffix="""
      po->inputs.assign(in,in+inc);
    }
  }
}
int main(){
 int n; std::cin>>n;
 std::vector<WerkOp> data(n);
 List ops; WerkPage page{&ops};
 for(auto& o:data){
 std::cin>>o.PosX>>o.PosY>>o.Width>>o.Hide>>o.Bypass;
 o.Page=&page;o.id=ops.GetCount();ops.ops.push_back(&o);}
 page.Connect1();
 for(auto& o:data){for(auto p:o.inputs) std::cout<<p->id<<" ";std::cout<<"\\n";}
}
"""
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp)/"reference.cpp"
    binary = Path(tmp)/"reference"
    source.write_text(prefix+src+suffix)
    subprocess.run(["c++", "-std=c++20", source, "-o", binary], check=True)
    rng = random.Random(42)
    for page in range(250):
        blocks = []
        for y in range(9):
            x = 0
            while x < 24:
                width = rng.randint(1, 6)
                blocks.append(dict(x=x, y=y, width=width, bypass=rng.random() < .25,
                                   hidden=rng.random() < .15))
                x += width + rng.randrange(3)
        rng.shuffle(blocks)
        expected = wz3grid.connect(blocks, binary)
        actual = wz3grid.connect(blocks)
        if expected != actual:
            raise RuntimeError(f"Different input order on page {page}")
    print("250 layouts match the upstream geometric pass")
