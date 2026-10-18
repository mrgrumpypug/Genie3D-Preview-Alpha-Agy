"""
test_reconstruction_planner.py — Unit tests for ReconstructionViewPlanner.

Verifies:
- Geometric classification across all 7 geometric categories + generic fallback.
- Explicit user camera overrides (front, side, top, rear, 3/4) and their priority.
- Canonical default angles and angle ranges.
- Context-aware negative prompts (e.g. never forbidding front view when front was selected).
- Model-agnostic prompt adapters for Generic and FLUX.
- Plan serialization round-trip.
"""

import sys
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from genie3d_api.reconstruction_planner import (
    ReconstructionViewPlan,
    ObjectClass,
    get_reconstruction_planner,
    classify_geometric_category,
    parse_explicit_view_intent,
)


def test_geometric_classification():
    planner = get_reconstruction_planner()

    # 1. Vehicle / elongated
    plan_car = planner.plan_view("A sleek modern electric sports car with gullwing doors")
    assert plan_car.object_class == ObjectClass.VEHICLE_ELONGATED.value
    assert plan_car.yaw_deg == 35.0
    assert plan_car.pitch_deg == 7.0
    assert plan_car.yaw_range == (30.0, 40.0)
    assert "elongated" in plan_car.reasoning_tags

    # 2. Humanoid / articulated
    plan_robot = planner.plan_view("A futuristic cyberpunk humanoid robot with glowing joints")
    assert plan_robot.object_class == ObjectClass.HUMANOID_ARTICULATED.value
    assert plan_robot.yaw_deg == 25.0
    assert plan_robot.pitch_deg == 3.0
    assert plan_robot.yaw_range == (20.0, 30.0)
    assert plan_robot.occlusion_priority == "high"

    # 3. Quadruped / creature
    plan_dog = planner.plan_view("A golden retriever puppy sitting on grass")
    assert plan_dog.object_class == ObjectClass.QUADRUPED_CREATURE.value
    assert plan_dog.yaw_deg == 30.0
    assert plan_dog.pitch_deg == 5.0
    assert plan_dog.yaw_range == (25.0, 40.0)

    # 4. Rotational symmetric
    plan_bottle = planner.plan_view("An ancient glass potion bottle with a cork stopper")
    assert plan_bottle.object_class == ObjectClass.ROTATIONAL_SYMMETRIC.value
    assert plan_bottle.yaw_deg == 15.0
    assert plan_bottle.pitch_deg == 7.0
    assert plan_bottle.symmetry == "rotational"

    # 5. Thin planar
    plan_monitor = planner.plan_view("A thin curved OLED gaming monitor on a stand")
    assert plan_monitor.object_class == ObjectClass.THIN_PLANAR.value
    assert plan_monitor.yaw_deg == 35.0
    assert plan_monitor.pitch_deg == 7.0

    # 6. Front-dominant
    plan_mask = planner.plan_view("An ornate golden tribal mask with sapphire eyes")
    assert plan_mask.object_class == ObjectClass.FRONT_DOMINANT.value
    assert plan_mask.yaw_deg == 15.0
    assert plan_mask.pitch_deg == 5.0

    # 7. Organic sculptural
    plan_crystal = planner.plan_view("A cluster of purple amethyst crystals with jagged edges")
    assert plan_crystal.object_class == ObjectClass.ORGANIC_SCULPTURAL.value
    assert plan_crystal.yaw_deg == 30.0
    assert plan_crystal.pitch_deg == 8.0

    # 8. Generic fallback
    plan_generic = planner.plan_view("A mysterious geometric artifact from outer space")
    assert plan_generic.object_class == ObjectClass.GENERIC.value
    assert plan_generic.yaw_deg == 30.0
    assert plan_generic.pitch_deg == 7.0

    print("[PASS] test_geometric_classification")


def test_explicit_camera_compilation_has_no_conflicting_class_guidance():
    planner = get_reconstruction_planner()
    for view, expected in (("top", "overhead top-down"), ("front", "direct frontal"), ("side", "side profile"), ("rear", "rear back")):
        plan = planner.plan_view("a thin monitor", user_view_override=view)
        positive, negative = planner.adapt_prompt(plan, "a thin monitor", "flux2-klein-4b")
        assert expected in positive
        assert "three-quarter" not in positive
        assert plan.intent_source == "picker"
        assert plan.requested_view == view
    top = planner.plan_view("a vase", user_view_override="top")
    positive, negative = planner.adapt_prompt(top, "a vase", "generic")
    assert "frontal view" not in positive
    assert "overhead top-down" in positive
    assert "eye-level view" in negative
    explicit = planner.plan_view("a tribal mask", user_view_override="three_quarter")
    assert explicit.yaw_deg == 45.0
    assert explicit.intent_source == "picker"
    try:
        planner.plan_view("a chair", user_view_override="unexpected-camera")
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown view must not silently compile as three-quarter")


def test_user_intent_priority():
    planner = get_reconstruction_planner()

    # User explicitly requests front view of a sports car (which normally defaults to 35° yaw)
    plan_front_car = planner.plan_view("Front view of a futuristic sports car")
    assert plan_front_car.object_class == ObjectClass.VEHICLE_ELONGATED.value
    assert plan_front_car.user_override == "front"
    assert plan_front_car.yaw_deg == 0.0
    assert plan_front_car.pitch_deg == 0.0
    assert plan_front_car.orientation == "front"

    # User explicitly requests side profile of a robot
    plan_side_robot = planner.plan_view("Side profile of a combat robot")
    assert plan_side_robot.user_override == "side"
    assert plan_side_robot.yaw_deg == 90.0
    assert plan_side_robot.pitch_deg == 0.0
    assert plan_side_robot.orientation == "side"

    # User explicitly requests rear three quarter view
    plan_rear = planner.plan_view("Rear three-quarter view of a vintage spaceship")
    assert plan_rear.user_override == "rear_three_quarter"
    assert plan_rear.yaw_deg == 145.0
    assert plan_rear.orientation == "rear_three_quarter"

    # Direct UI override argument takes precedence over prompt text
    plan_ui_override = planner.plan_view("A sports car", user_view_override="front")
    assert plan_ui_override.user_override == "front"
    assert plan_ui_override.yaw_deg == 0.0

    print("[PASS] test_user_intent_priority")


def test_context_aware_negative_prompts():
    planner = get_reconstruction_planner()

    # Normal 3/4 plan: negative prompt SHOULD disallow flat front and flat side
    plan_normal = planner.plan_view("A delivery van")
    _, neg_normal = planner.adapt_prompt(plan_normal, "A delivery van", model_id="test-negative-prompt-model")
    assert "direct front view" in neg_normal
    assert "direct side profile" in neg_normal

    # User-requested front view: negative prompt MUST NOT forbid front view!
    plan_front = planner.plan_view("Front view of a delivery van")
    _, neg_front = planner.adapt_prompt(plan_front, "Front view of a delivery van", model_id="test-negative-prompt-model")
    assert "direct front view" not in neg_front
    assert "flat front view" not in neg_front
    assert "side view" in neg_front

    print("[PASS] test_context_aware_negative_prompts")


def test_model_prompt_adapters():
    planner = get_reconstruction_planner()
    plan = planner.plan_view("A red sports car")

    # Generic adapter (negative prompt enabled)
    generic_manifest = {"capabilities": {"negative_prompt": True}}
    pos_generic, neg_generic = planner.adapt_prompt(plan, "A red sports car", model_id="test-negative-prompt-model", manifest=generic_manifest)
    assert "35 degrees" in pos_generic
    assert neg_generic is not None
    assert "cluttered background" in neg_generic

    # FLUX adapter (negative prompt disabled in manifest)
    flux_manifest = {"capabilities": {"negative_prompt": False}}
    pos_flux, neg_flux = planner.adapt_prompt(plan, "A red sports car", model_id="flux2-klein-4b", manifest=flux_manifest)
    assert "35 degrees" in pos_flux
    assert "No cropping, entire object is completely visible" in pos_flux
    assert neg_flux is None

    print("[PASS] test_model_prompt_adapters")


def test_plan_serialization():
    planner = get_reconstruction_planner()
    plan = planner.plan_view("A cyberpunk motorcycle")
    d = plan.to_dict()

    assert isinstance(d, dict)
    assert d["object_class"] == ObjectClass.VEHICLE_ELONGATED.value
    assert d["yaw_deg"] == 35.0
    assert isinstance(d["yaw_range"], list)

    restored = ReconstructionViewPlan.from_dict(d)
    assert restored.object_class == plan.object_class
    assert restored.yaw_deg == plan.yaw_deg
    assert restored.yaw_range == plan.yaw_range

    print("[PASS] test_plan_serialization")


if __name__ == "__main__":
    test_geometric_classification()
    test_user_intent_priority()
    test_context_aware_negative_prompts()
    test_model_prompt_adapters()
    test_plan_serialization()
    print("\nAll ReconstructionViewPlanner unit tests passed successfully!")
