# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/pydata/pydata-sphinx-theme/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                            |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------------------------ | -------: | -------: | -------: | -------: | ------: | --------: |
| src/pydata\_sphinx\_theme/\_\_init\_\_.py       |      148 |       17 |       62 |       11 |     86% |52, 63, 66-\>70, 86-87, 93-94, 159, 174, 191, 194, 238-\>249, 240-\>249, 250-259, 314-315 |
| src/pydata\_sphinx\_theme/dark\_mode\_images.py |       87 |        2 |       40 |        3 |     96% |37, 126-\>125, 134 |
| src/pydata\_sphinx\_theme/logo.py               |       41 |        1 |       18 |        1 |     97% |        76 |
| src/pydata\_sphinx\_theme/pygments.py           |       45 |        1 |       16 |        1 |     97% |        75 |
| src/pydata\_sphinx\_theme/short\_link.py        |       57 |        1 |       34 |        5 |     93% |93-\>95, 98-\>125, 101-\>125, 114, 117-\>125 |
| src/pydata\_sphinx\_theme/toctree.py            |      310 |       16 |      170 |       19 |     93% |99-102, 106-\>exit, 179, 235-236, 381, 429-\>427, 432, 434-\>468, 451-\>455, 501-\>499, 522, 533, 573, 577, 634, 637, 719, 826, 847-\>835, 854 |
| src/pydata\_sphinx\_theme/translator.py         |       42 |       19 |       14 |        1 |     50% |42-65, 72-73, 93-95, 107-116 |
| src/pydata\_sphinx\_theme/utils.py              |       66 |        1 |       30 |        2 |     97% |33, 79-\>exit |
| **TOTAL**                                       |  **823** |   **58** |  **394** |   **43** | **91%** |           |

1 file skipped due to complete coverage.


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/pydata/pydata-sphinx-theme/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/pydata/pydata-sphinx-theme/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/pydata/pydata-sphinx-theme/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/pydata/pydata-sphinx-theme/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Fpydata%2Fpydata-sphinx-theme%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/pydata/pydata-sphinx-theme/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.