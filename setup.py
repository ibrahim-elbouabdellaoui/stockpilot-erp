from setuptools import find_packages, setup


setup(
    name="stockpilot",
    version="0.1.0",
    description="Inventory management enhancements for ERPNext",
    packages=find_packages("stockpilot"),
    package_dir={"": "stockpilot"},
    include_package_data=True,
    zip_safe=False,
    python_requires=">=3.10",
)
