// Bounded adapter to salvipeter/quadfit's original bsplineFit surface routine.
// Only the sample-grid surface fitter is linked; no CGAL jet fitting or UI.
#include <fstream>
#include <iomanip>
#include <cmath>
#include <stdexcept>
#include "bspline-fit.hh"

int main(int argc, char** argv) {
  try {
    if (argc != 3) throw std::runtime_error("Usage: genie-surface-fit input.txt output.txt");
    std::ifstream input(argv[1]);
    input.exceptions(std::ios::failbit | std::ios::badbit);
    size_t count;
    input >> count;
    if (count == 0 || count > 4096) throw std::runtime_error("Patch count exceeds worker bound");
    std::ofstream output(argv[2]);
    output.exceptions(std::ios::failbit | std::ios::badbit);
    output << std::setprecision(17) << count << '\n';
    const Geometry::DoubleVector knots = {0,0,0,0,1,1,1,1};
    for (size_t patch = 0; patch < count; ++patch) {
      size_t resolution;
      double penalty;
      input >> resolution >> penalty;
      if (resolution < 3 || resolution > 16 || !std::isfinite(penalty) || penalty < 0 || penalty > 100)
        throw std::runtime_error("Invalid fitting budget");
      Geometry::PointVector poles(16), samples((resolution+1)*(resolution+1));
      for (auto& list : {&poles, &samples}) for (auto& p : *list) for (size_t k=0;k<3;++k) {
        input >> p[k];
        if (!std::isfinite(p[k])) throw std::runtime_error("Non-finite fitting input");
      }
      Geometry::BSSurface surface(3,3,knots,knots,poles);
      bsplineFit(surface, resolution, samples, [](size_t i,size_t j) -> MoveConstraint {
        if (i==0 || j==0 || i==3 || j==3) return MoveType::Fixed{};
        return MoveType::Free{};
      }, penalty, false);
      for (const auto& p : surface.controlPoints()) {
        for (size_t k=0;k<3;++k) {
          if (!std::isfinite(p[k])) throw std::runtime_error("Surface fit failed to produce finite controls");
          output << p[k] << ' ';
        }
        output << '\n';
      }
    }
    return 0;
  } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
