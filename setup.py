from setuptools import find_packages, setup

setup(
    name="artifact-gate-eval",
    version="1.0.0",
    packages=find_packages(include=["baseline_app*", "evaluator*"]),
    python_requires=">=3.9",
    install_requires=[
        "fastapi",
        "httpx",
        "pydantic",
        "pyyaml",
        "uvicorn",
    ],
    extras_require={
        "llm": ["openai>=1.0,<2"],
    },
)
