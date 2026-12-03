from pathlib import Path

import pytest

import main


def _테스트_설정():
    return {
        "날짜열": "날짜",
        "분류열": "음식종류",
        "수치열": "금액",
        "최댓값": 80000,
        "단위": "원",
    }


def test_정제는_최댓값과_0원을_유효하게_포함한다():
    rows = [
        {"날짜": "2025-01-01", "음식종류": "치킨", "금액": "80000"},
        {"날짜": "2025-01-02", "음식종류": "분식", "금액": "0"},
    ]

    kept, discarded = main.정제(rows, _테스트_설정())

    assert kept == [
        ("2025-01-01", "치킨", 80000),
        ("2025-01-02", "분식", 0),
    ]
    assert sum(discarded.values()) == 0


def test_정제는_중복과_잘못된_금액을_제외한다():
    rows = [
        {"날짜": "2025-01-01", "음식종류": "치킨", "금액": "20000"},
        {"날짜": "2025-01-01", "음식종류": "치킨", "금액": "20000"},
        {"날짜": "2025-01-02", "음식종류": "분식", "금액": ""},
        {"날짜": "2025-01-02", "음식종류": "분식", "금액": "많이"},
        {"날짜": "2025-01-02", "음식종류": "분식", "금액": "80001"},
        {"날짜": "2025-01-02", "음식종류": "분식", "금액": "-1"},
    ]

    kept, discarded = main.정제(rows, _테스트_설정())

    assert kept == [("2025-01-01", "치킨", 20000)]
    assert discarded == {
        "수치가 비어 있음": 1,
        "숫자가 아님": 1,
        "범위 밖": 2,
        "중복 행": 1,
    }


def test_빈_입력은_분석할_행이_없음을_알린다(capsys):
    kept, discarded = main.정제([], _테스트_설정())

    assert kept == []
    assert sum(discarded.values()) == 0

    main.분석하고_출력하기(kept, _테스트_설정())

    assert "전체 평균: 분석할 행이 없습니다" in capsys.readouterr().out


def test_없는_파일은_파일_오류를_전달한다(tmp_path):
    with pytest.raises(FileNotFoundError):
        main.읽기(tmp_path / "missing.csv")


def test_배달주문_데이터_결과가_기록된_수치와_일치한다(monkeypatch, capsys):
    monkeypatch.chdir(Path(__file__).resolve().parent)

    main.main([])
    output = capsys.readouterr().out

    assert "읽은 행 수: 105" in output
    assert "분석할 행 수: 88" in output
    assert "버린 행 수: 17  (수치가 비어 있음 4 · 숫자가 아님 0 · 범위 밖 0 · 중복 행 13)" in output


def test_부분_검색은_대소문자를_무시하고_빈_검색어를_거부한다():
    orders = [
        ("2025-01-01", "치킨", 20000),
        ("2025-01-02", "피자", 30000),
    ]

    assert main.찾기(orders, " 치 ") == [orders[0]]
    with pytest.raises(ValueError, match="검색어는 비어 있을 수 없습니다"):
        main.찾기(orders, "  ")


def test_찾기_옵션은_일치하는_주문과_합계를_출력한다(monkeypatch, capsys):
    monkeypatch.chdir(Path(__file__).resolve().parent)

    main.main(["--find", "치킨"])
    output = capsys.readouterr().out

    assert "[검색 결과: 치킨]" in output
    assert "검색된 주문 수: 16건" in output
    assert "검색 합계: 447,821 원" in output
    assert "[분류별 합계]" not in output


def test_찾기_옵션은_결과_없음과_빈_검색어를_처리한다(monkeypatch, capsys):
    monkeypatch.chdir(Path(__file__).resolve().parent)

    main.main(["--find", "없는 음식"])
    assert "검색된 주문이 없습니다" in capsys.readouterr().out

    with pytest.raises(SystemExit) as error:
        main.main(["--find", " "])

    assert error.value.code == 2
    assert "--find 뒤에 비어 있지 않은 검색어를 입력하세요" in capsys.readouterr().err
