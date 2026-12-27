from setuptools import find_packages, setup

with open("README.md", encoding="utf-8") as readme:
    long_description = readme.read()

setup(
    name="stockpilot",
    version="0.0.1",
    description="ERPNext application for StockPilot inventory management",
    long_description=long_description,
    author="StockPilot",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=[],
)