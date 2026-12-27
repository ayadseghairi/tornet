import re

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("tornet/_version.py", "r", encoding="utf-8") as fh:
    version = re.search(r'^__version__ = "([^"]+)"$', fh.read(), re.M).group(1)

setup(
    name='python-tornet',
    version=version,
    packages=find_packages(),
    install_requires=[
        # The socks extra (PySocks) is required: without it requests cannot
        # reach the Tor SOCKS port at all.
        'requests[socks]',
    ],
    entry_points={
        'console_scripts': [
            'tornet=tornet.tornet:main',
        ],
    },
    author='Ayad Seghiri',
    author_email='seghiri.ayad@univ-khenchela.dz',
    description='TorNet - Automate IP address changes using Tor',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/ayadseghairi/tornet',
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: POSIX :: Linux',
    ],
    # Python 3.6 is not supported: subprocess.run(capture_output=...) needs 3.7.
    python_requires='>=3.7',
)
