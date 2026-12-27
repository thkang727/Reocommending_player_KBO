from moneyball import __doc__


def test_package_imports():
    # 패키지가 import되는지만 확인한다. 설치나 폴더 구조가 깨졌을 때 가장 먼저 실패하는 테스트.
    assert __doc__ == "Core package for KBO player recommendations."
