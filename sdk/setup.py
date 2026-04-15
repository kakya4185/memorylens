from setuptools import setup, find_packages

setup(
    name="memorylens",
    version="0.1.0",
    description="See what your AI actually needs — prompt analysis & compression SDK.",
    long_description=open("README.md").read() if __import__("os").path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="kakya4185",
    url="https://github.com/kakya4185/memorylens",
    packages=find_packages(),
    install_requires=["tiktoken>=0.5.0"],
    entry_points={
        "console_scripts": [
            "memorylens=memorylens.cli:main",
        ],
    },
    python_requires=">=3.9",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
