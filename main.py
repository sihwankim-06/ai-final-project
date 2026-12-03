# -*- coding: utf-8 -*-
"""배달 주문 CSV 를 읽어 음식 종류별로 분석하는 프로그램.

실행
    python main.py

음식 종류 찾기
    python main.py --find 치킨
"""
import argparse
import csv

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {
        "수치가 비어 있음": 0,
        "숫자가 아님": 0,
        "범위 밖": 0,
        "중복 행": 0,
    }
    확인한_주문들 = set()

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        날짜 = 행[설정["날짜열"]]
        주문 = (날짜, 분류, 값)
        if 주문 in 확인한_주문들:
            버림["중복 행"] += 1
            continue

        확인한_주문들.add(주문)
        남김.append(주문)

    return 남김, 버림


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0
    for 날짜, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        if 분류 not in 최대 or 값 > 최대[분류]:
            최대[분류] = 값
        전체합 += 값

    print()
    print("[분류별 합계]")
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %-12s %10s %s" % (분류, format(합계[분류], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" % (분류, format(건수[분류], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" % (분류, format(최대[분류], ","), 단위))

    print()
    if 남김:
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 찾기(남김, 검색어):
    """음식 종류에 검색어가 포함된 주문을 돌려준다."""
    검색어 = 검색어.strip().casefold()
    if not 검색어:
        raise ValueError("검색어는 비어 있을 수 없습니다.")
    return [주문 for 주문 in 남김 if 검색어 in 주문[1].casefold()]


def main(인수=None):
    파서 = argparse.ArgumentParser(description="배달 주문 CSV 분석")
    파서.add_argument(
        "--find",
        metavar="KEYWORD",
        dest="검색어",
        help="음식 종류에서 검색어를 찾습니다 (부분 일치)",
    )
    명령 = 파서.parse_args(인수)
    if 명령.검색어 is not None and not 명령.검색어.strip():
        파서.error("--find 뒤에 비어 있지 않은 검색어를 입력하세요")

    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if 명령.검색어 is None:
        분석하고_출력하기(남김, 설정)
        return

    결과 = 찾기(남김, 명령.검색어)
    print()
    print("[검색 결과: %s]" % 명령.검색어)
    if not 결과:
        print("검색된 주문이 없습니다")
        return

    for 날짜, 분류, 값 in 결과:
        print("  %s  %-12s %10s %s" % (날짜, 분류, format(값, ","), 설정["단위"]))
    print("검색된 주문 수: %d건" % len(결과))
    print("검색 합계: %s %s" % (format(sum(값 for _, _, 값 in 결과), ","), 설정["단위"]))


if __name__ == "__main__":
    main()
