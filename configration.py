MODEL_TO_CATEOGRY={"1":"Openrouter","2":"Nvidia"}
NUMBER_TO_CATEGORY={"1":"Speed","2":"Research","3":"Coding","4":"Business"}

MODEL_CATEGORIES={
    "Speed":[
        "nvidia/nemotron-3.5-lightning:free",
        "liquid/lfm-3-1.7b:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
    ],
    "Research":[
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "prime-intellect/intellect-4:free",
        "google/gemma-4-31b-it:free",
        "z-ai/glm-5.3:free"
    ],
    "Coding":[
        "recursive/flint-v1.1:free",
        "particle-ai/particle-1:free",
        "z-ai/glm-5.3:free"
    ],
    "Business":[
        "nvidia/nemotron-3.5-super-vl:free",
        "google/gemma-4-31b-it:free",
        "prime-intellect/intellect-4:free",
        "nvidia/nemotron-3-ultra-550b-a55b:free"
    ]
}

MODEL_CATEGORIES_NVIDIA={
    "Speed":["nvidia/nemotron-3-nano-omni-30b-a3b-reasoning","google/gemma-4-31b-it","openai/gpt-oss-20b"],
    "Research":["deepseek-ai/deepseek-v4-flash-0731", "deepseek-ai/deepseek-v4-pro-0813","nvidia/nemotron-3-ultra-550b-a55b","google/diffusiongemma-26b-a4b-it"],
    "Coding":["poolside/laguna-xs-2.1", "nvidia/nemotron-3-ultra-550b-a55b","mistralai/mistral-nemotron","nvidia/nemotron-3-super-120b-a12b","google/diffusiongemma-26b-a4b-it"],
    "Business":["nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "google/gemma-4-31b-it","openai/gpt-oss-20b","nvidia/nemotron-3-super-120b-a12b"]
}

FREE_MODELS=[
    "nvidia/nemotron-3.5-lightning:free",
    "liquid/lfm-3-1.7b:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
]

FREE_MODELS_NVIDIA=["google/diffusiongemma-26b-a4b-it","nvidia/nemotron-3-nano-omni-30b-a3b-reasoning","google/gemma-4-31b-it","openai/gpt-oss-20b"]
FREE_MODELS_GROQ=["openai/gpt-oss-20b","groq/compound-mini","groq/compound","openai/gpt-oss-120b"]

global_fallback_openrouter=list(dict.fromkeys(m for models in MODEL_CATEGORIES.values() for m in models))
global_fallback_nvidia=list(dict.fromkeys(m for models in MODEL_CATEGORIES_NVIDIA.values() for m in models))+["moonshotai/kimi-k3"]

OPENROUTER_URL="https://"+"openrouter.ai"+"/api/v1"
NVIDIA_URL="https://"+"integrate.api."+"nvidia.com"+"/v1"

PROVIDER_CONFIG={
    "Openrouter":(OPENROUTER_URL,"OPENROUTER_API_KEY",MODEL_CATEGORIES,FREE_MODELS,global_fallback_openrouter,"NVIDIA LM"),
    "Nvidia":(NVIDIA_URL,"NVIDIA_API_KEY",MODEL_CATEGORIES_NVIDIA,FREE_MODELS_NVIDIA,global_fallback_nvidia,"OPENROUTER")
}
