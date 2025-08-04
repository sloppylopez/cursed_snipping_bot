"""
Setup script for Snipper Bot package.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
readme_path = Path(__file__).parent / "README.md"
long_description = ""
if readme_path.exists():
    with open(readme_path, "r", encoding="utf-8") as f:
        long_description = f.read()

# Read requirements
requirements_path = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_path.exists():
    with open(requirements_path, "r", encoding="utf-8") as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="snipper-bot",
    version="2.0.0",
    author="Snipper Bot Team",
    author_email="team@snipperbot.com",
    description="Ultra-Fast Binance New Listing Sniper Bot",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/snipperbot/snipper-bot",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial :: Investment",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.950",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "snipper-bot=snipper_bot.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "snipper_bot": ["*.md", "*.txt"],
    },
    keywords="trading bot binance cryptocurrency sniper new listings",
    project_urls={
        "Bug Reports": "https://github.com/snipperbot/snipper-bot/issues",
        "Source": "https://github.com/snipperbot/snipper-bot",
        "Documentation": "https://snipperbot.readthedocs.io/",
    },
) 