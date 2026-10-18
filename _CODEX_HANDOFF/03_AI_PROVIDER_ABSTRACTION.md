> Historical handoff retained on 2026-09-12. Implementation claims and migration tags require source verification; designs may be proposals. Start with [current agent guidance](../AGENTS.md) and [audit findings](../docs/agent/AUDIT.md). This document does not authorize deletions or migrations.

# 03 — AI Provider Abstraction Layer

**Target Audience:** Codex, Software Engineers, AI System Designers  
**Focus:** Pluggable Multi-Provider Architecture for 2D Concept Synthesis & Multimodal Reasoning  

---

## 1. Architectural Motivation

In early iterations of Genie 3D, concept generation and vision analysis were tightly coupled to specific local diffusion models (`stabilityai/sd-turbo` in `concept_generator.py`) or ad-hoc cloud scripts.

Hardcoding specific AI providers (e.g. Gemini, OpenAI, Anthropic, or SD-Turbo) directly into business logic creates severe friction:
- It makes switching models or running offline painful.
- It prevents users from utilizing their existing API keys.
- It prevents hybrid workflows (e.g., using Gemini for prompt understanding, DALL-E 3 for high-res concept generation, and local models for segmentation).

### The Target Decoupled Architecture

```
                                  ┌── Google Gemini (2.0 Flash / Pro / Imagen)
                                  ├── OpenAI (GPT-4o / DALL-E 3)
Genie 3D Core ──► AIProvider Interface ├── Anthropic (Claude 3.5 Sonnet)
                                  ├── Local Diffusion (SD-Turbo / Flux)
                                  └── Local Server (Ollama / vLLM / LocalAI)
```

By introducing an abstract `AIProvider` contract, Genie 3D's core never needs to know who is generating or analyzing images.

---

## 2. Interface Contract Specification

### 2.1. Data Models (Python Dataclasses)

```python
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class ProviderType(str, Enum):
    LOCAL_DIFFUSION = "local_diffusion"
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    CUSTOM = "custom"


@dataclass
class ProviderCapabilities:
    supports_text2image: bool = True
    supports_image_analysis: bool = False
    supports_prompt_enhancement: bool = True
    supports_streaming: bool = False
    max_resolution: tuple[int, int] = (1024, 1024)
    typical_latency_ms: int = 1500


@dataclass
class ConceptRequest:
    prompt: str
    negative_prompt: Optional[str] = None
    seed: Optional[int] = None
    width: int = 512
    height: int = 512
    isolate_subject: bool = True
    style_preset: str = "studio_product"
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConceptResponse:
    image_bytes: bytes
    format: str = "png"
    has_alpha: bool = True
    used_seed: Optional[int] = None
    prompt_used: str = ""
    provider_name: str = ""
    latency_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VisionAnalysisRequest:
    image_bytes: bytes
    query: str = "Identify the primary subject, bounding dimensions, and recommend 3D modeling presets."
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VisionAnalysisResponse:
    subject_description: str
    suggested_preset: str  # "Low", "Medium", "High", "Ultra"
    detected_symmetry: bool = False
    has_complex_base: bool = False
    raw_response: str = ""
```

### 2.2. Abstract Base Class (`AIProvider`)

```python
from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Abstract Interface defining capabilities for generative intelligence in Genie 3D."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique provider identifier (e.g., 'gemini_flash', 'local_sdturbo')."""
        pass

    @abstractmethod
    def get_capabilities(self) -> ProviderCapabilities:
        """Return provider capabilities and constraints."""
        pass

    @abstractmethod
    def generate_concept(self, request: ConceptRequest) -> ConceptResponse:
        """Generate an isolated 2D concept image ready for Step 2 segmentation."""
        pass

    def enhance_prompt(self, raw_prompt: str) -> str:
        """
        Optional hook to enrich user prompt with 3D-friendly tokens
        (e.g., orthographic lighting, clean edges, plain background).
        """
        isolation_tokens = "single centered object, isolated, plain white background, neutral lighting"
        return f"{raw_prompt.strip()}, {isolation_tokens}"

    def analyze_image(self, request: VisionAnalysisRequest) -> VisionAnalysisResponse:
        """Optional hook for multimodal inspection of the subject before 3D synthesis."""
        raise NotImplementedError(f"Provider {self.name} does not support vision analysis.")
```

---

## 3. Concrete Provider Implementations

### 3.1. Local SD-Turbo Provider (Current Production Default)
- **Engine**: HuggingFace `diffusers` with `stabilityai/sd-turbo` + `rembg`.
- **Benefits**: Completely offline, zero API fees, fast ~0.5s generation.
- **Constraints**: Requires ~2.5 GB VRAM during inference (evicted immediately post-run).

```python
class LocalSDTurboProvider(AIProvider):
    def __init__(self, device: str = "cuda"):
        self.device = device

    @property
    def name(self) -> str:
        return "local_sd_turbo"

    def get_capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_text2image=True,
            supports_image_analysis=False,
            supports_prompt_enhancement=True,
            typical_latency_ms=600,
        )

    def generate_concept(self, request: ConceptRequest) -> ConceptResponse:
        import time, io, torch
        from genie3d_api.concept_generator import _get_pipeline, ISOLATION_TOKENS, NEGATIVE_PROMPT
        from rembg import remove as remove_bg

        start = time.perf_counter()
        pipe = _get_pipeline()
        full_prompt = f"{request.prompt}, {ISOLATION_TOKENS}"

        seed = request.seed if request.seed and request.seed > 0 else 12345
        generator = torch.Generator(device=pipe.device).manual_seed(int(seed))

        res = pipe(
            prompt=full_prompt,
            negative_prompt=NEGATIVE_PROMPT,
            num_inference_steps=2,
            guidance_scale=0.0,
            generator=generator,
            width=request.width,
            height=request.height,
        )

        out_img = res.images[0].convert("RGB")
        out_rgba = remove_bg(out_img) if request.isolate_subject else out_img.convert("RGBA")

        buf = io.BytesIO()
        out_rgba.save(buf, format="PNG")

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        return ConceptResponse(
            image_bytes=buf.getvalue(),
            used_seed=seed,
            prompt_used=full_prompt,
            provider_name=self.name,
            latency_ms=(time.perf_counter() - start) * 1000.0,
        )
```

### 3.2. Google Gemini Provider
- **Engine**: `google-genai` SDK or REST API.
- **Benefits**: Zero local VRAM usage; outstanding prompt understanding and multimodal spatial reasoning.
- **Role**: High-precision concept generation via Imagen 3 / Gemini Flash, plus automatic recommendation of octree resolution based on visual complexity.

```python
class GeminiProvider(AIProvider):
    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model

    @property
    def name(self) -> str:
        return f"gemini_{self.model}"

    def get_capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_text2image=True,
            supports_image_analysis=True,
            supports_prompt_enhancement=True,
            typical_latency_ms=1800,
        )

    def generate_concept(self, request: ConceptRequest) -> ConceptResponse:
        # Calls Gemini Imagen endpoint with background isolation tokens
        ...

    def analyze_image(self, request: VisionAnalysisRequest) -> VisionAnalysisResponse:
        # Sends input image to Gemini 2.0 Flash to inspect for thin features, pedestals, and symmetry
        ...
```

### 3.3. OpenAI Provider
- **Engine**: `openai` client.
- **Benefits**: High visual quality concepts via DALL-E 3; GPT-4o for structural geometry advice.

```python
class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key

    @property
    def name(self) -> str:
        return "openai_dalle3"

    def get_capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(supports_text2image=True, supports_image_analysis=True)

    def generate_concept(self, request: ConceptRequest) -> ConceptResponse:
        ...
```

### 3.4. Ollama Local Server Provider
- **Engine**: Local HTTP calls to `http://localhost:11434`.
- **Benefits**: Fully private, open-weights models (e.g. LLaVA, Moondream, Gemma-2) for vision analysis and prompt engineering without third-party cloud data transmission.

---

## 4. Provider Registry & Dynamic Fallback Cascade

The `ProviderRegistry` acts as the single point of access for all AI tasks, supporting seamless runtime fallback:

```python
class ProviderRegistry:
    def __init__(self):
        self._providers: Dict[str, AIProvider] = {}
        self._active_provider: str = "local_sd_turbo"
        self._fallback_order: List[str] = ["gemini", "openai", "local_sd_turbo"]

    def register(self, provider: AIProvider):
        self._providers[provider.name] = provider

    def get_active(self) -> AIProvider:
        return self._providers.get(self._active_provider) or list(self._providers.values())[0]

    def set_active(self, name: str):
        if name in self._providers:
            self._active_provider = name

    def generate_with_fallback(self, request: ConceptRequest) -> ConceptResponse:
        """Attempts generation using the active provider, falling back down the cascade if API limits or errors occur."""
        order = [self._active_provider] + [p for p in self._fallback_order if p != self._active_provider]
        errors = []

        for p_name in order:
            provider = self._providers.get(p_name)
            if not provider:
                continue
            try:
                return provider.generate_concept(request)
            except Exception as e:
                errors.append(f"{p_name}: {str(e)}")
                continue

        raise RuntimeError(f"All AI Providers failed: {'; '.join(errors)}")
```

---

## 5. Frontend Integration & Developer Controls

In the Genie 3D interface (`genie3d-app/src/components/DevTools/DevToolsModal.tsx`), this abstraction manifests as a selectable dropdown:
- **Concept Engine**: `[ Local SD-Turbo (Offline) | Gemini 2.0 Flash | OpenAI DALL-E 3 | Ollama (Local) ]`
- **API Key Inputs**: Stored securely in OS user settings or `localStorage`.
- **Fallback Indicator**: When an external API key is exhausted or encounters a 429 rate limit, the UI displays a notification (`⚡ Cloud quota exceeded, switched to Local SD-Turbo`) without failing the user's workflow.

