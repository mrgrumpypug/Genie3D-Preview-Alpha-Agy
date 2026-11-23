// Genie adapter over pinned OpenSubdiv Far. No imported renderer or model code.
#include <opensubdiv/far/topologyDescriptor.h>
#include <opensubdiv/far/topologyRefinerFactory.h>
#include <opensubdiv/far/patchTableFactory.h>
#include <opensubdiv/far/stencilTableFactory.h>
#include <opensubdiv/far/stencilTable.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <vector>

using namespace OpenSubdiv;
static void require(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
template<class T> void bytes(std::ofstream& out, const std::vector<T>& values) {
    out.write(reinterpret_cast<const char*>(values.data()), values.size()*sizeof(T));
}
int main(int argc, char** argv) {
  try {
    require(argc==3, "Usage: genie-subdivision INPUT.txt OUTPUT.bin");
    std::ifstream input(argv[1]); require(bool(input), "Cannot open input");
    int version=0,nv=0,nf=0,nc=0,ns=0;
    input>>version>>nv>>nf>>nc>>ns;
    require(version==2 && nv>=4 && nv<=20000 && nf>=1 && nf<=20000 && nc>=0 && nc<=20000 && ns>=1 && ns<=300000, "Invalid subdivision budget/header");
    std::vector<std::array<double,3>> points(nv);
    for(auto& p:points) for(auto& x:p) { input>>x;require(std::isfinite(x)&&std::abs(x)<=1e10,"Invalid control position"); }
    std::vector<int> counts(nf,4), faces(nf*4);
    for(auto& index:faces) { input>>index;require(index>=0&&index<nv,"Invalid face vertex"); }
    std::vector<int> creaseVertices(nc*2); std::vector<float> creaseWeights(nc);
    for(int i=0;i<nc;i++) {
        input>>creaseVertices[2*i]>>creaseVertices[2*i+1]>>creaseWeights[i];
        require(creaseVertices[2*i]>=0&&creaseVertices[2*i]<nv&&creaseVertices[2*i+1]>=0&&creaseVertices[2*i+1]<nv&&
            std::isfinite(creaseWeights[i])&&((creaseWeights[i]>=0&&creaseWeights[i]<=3)||creaseWeights[i]==10),"Invalid crease");
    }
    // One location array per sample preserves arbitrary caller ordering exactly.
    using Factory=Far::LimitStencilTableFactoryReal<double>;
    std::vector<double> u(ns),v(ns); Factory::LocationArrayVec locations(ns);
    for(int i=0;i<ns;i++) {
        int face=-1;input>>face>>u[i]>>v[i];
        require(face>=0&&face<nf&&std::isfinite(u[i])&&std::isfinite(v[i])&&u[i]>=0&&u[i]<=1&&v[i]>=0&&v[i]<=1,"Invalid surface location");
        locations[i].ptexIdx=face;locations[i].numLocations=1;locations[i].s=&u[i];locations[i].t=&v[i];
    }
    require(bool(input),"Truncated input");std::string tail;require(!(input>>tail),"Unexpected input tail");
    Far::TopologyDescriptor desc;
    desc.numVertices=nv;desc.numFaces=nf;desc.numVertsPerFace=counts.data();desc.vertIndicesPerFace=faces.data();
    desc.numCreases=nc;desc.creaseVertexIndexPairs=creaseVertices.data();desc.creaseWeights=creaseWeights.data();
    Sdc::Options scheme;scheme.SetVtxBoundaryInterpolation(Sdc::Options::VTX_BOUNDARY_EDGE_ONLY);
    Far::TopologyRefinerFactory<Far::TopologyDescriptor>::Options topoOptions(Sdc::SCHEME_CATMARK,scheme);
    topoOptions.validateFullTopology=true;
    std::unique_ptr<Far::TopologyRefiner> refiner(Far::TopologyRefinerFactory<Far::TopologyDescriptor>::Create(desc,topoOptions));
    require(bool(refiner),"OpenSubdiv rejected topology");
    Far::PatchTableFactory::Options patchOptions(4);patchOptions.SetPatchPrecision<double>();
    patchOptions.useInfSharpPatch=true;patchOptions.generateVaryingTables=false;
    patchOptions.endCapType=Far::PatchTableFactory::Options::ENDCAP_GREGORY_BASIS;
    refiner->RefineAdaptive(patchOptions.GetRefineAdaptiveOptions());
    require(refiner->GetNumVerticesTotal()<=4000000,"Refinement exceeded vertex budget");
    std::unique_ptr<const Far::PatchTable> patches(Far::PatchTableFactory::Create(*refiner,patchOptions));
    require(bool(patches),"Cannot construct patch table");
    std::unique_ptr<const Far::LimitStencilTableReal<double>> table(Factory::Create(*refiner,locations,nullptr,patches.get()));
    require(bool(table)&&table->GetNumStencils()==ns,"Incomplete limit evaluation");
    auto const& sizes=table->GetSizes();auto const& ids=table->GetControlIndices();auto const& w=table->GetWeights();
    auto const& du=table->GetDuWeights();auto const& dv=table->GetDvWeights();
    require(ids.size()<=8000000 && ids.size()==w.size()&&du.size()==w.size()&&dv.size()==w.size(),"Stencil budget or derivative mismatch");
    std::vector<uint32_t> offsets(ns+1),indices(ids.begin(),ids.end());
    std::vector<double> positions(ns*3),tangentsU(ns*3),tangentsV(ns*3);
    size_t offset=0;
    for(int row=0;row<ns;row++) {
        offsets[row]=static_cast<uint32_t>(offset);
        double total=0;
        for(int j=0;j<sizes[row];j++,offset++) {
            require(ids[offset]>=0&&ids[offset]<nv&&std::isfinite(w[offset])&&std::isfinite(du[offset])&&std::isfinite(dv[offset]),"Invalid basis weights");
            total+=w[offset];
            for(int axis=0;axis<3;axis++) {
                positions[row*3+axis]+=w[offset]*points[ids[offset]][axis];
                tangentsU[row*3+axis]+=du[offset]*points[ids[offset]][axis];
                tangentsV[row*3+axis]+=dv[offset]*points[ids[offset]][axis];
            }
        }
        require(std::abs(total-1)<1e-7,"Limit basis does not partition unity");
    }
    require(offset==ids.size(),"Unexpected stencil packing");offsets[ns]=static_cast<uint32_t>(offset);
    std::ofstream out(argv[2],std::ios::binary);require(bool(out),"Cannot open output");
    out.write("GNSUBD2\0",8);bytes(out,std::vector<uint32_t>{static_cast<uint32_t>(nv),static_cast<uint32_t>(ns),static_cast<uint32_t>(offset),4});
    bytes(out,offsets);bytes(out,indices);bytes(out,w);bytes(out,du);bytes(out,dv);
    bytes(out,positions);bytes(out,tangentsU);bytes(out,tangentsV);
    require(bool(out),"Cannot complete output");
    std::cout<<"{\"samples\":"<<ns<<",\"nonzeros\":"<<offset<<",\"controls\":"<<nv<<"}\n";
    return 0;
  } catch(const std::exception& error) { std::cerr<<error.what()<<"\n";return 2; }
}
