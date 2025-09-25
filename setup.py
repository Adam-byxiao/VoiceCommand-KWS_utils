#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="kws-test-utils",
    version="0.1.0",
    author="KWS Test Team",
    author_email="",
    description="关键词唤醒(KWS)测试工具集",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/VoiceCommand-KWS_utils",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "kws-test=kws_utils.cli:main",
            "kws-datagen=kws_utils.data_generator.cli:main",
            "kws-player=kws_utils.test_controller.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "kws_utils": ["configs/*.yaml", "templates/*.json"],
    },
)