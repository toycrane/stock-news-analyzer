# -*- coding: utf-8 -*-
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import time
import sys
import io
import re

# Windows 인코딩 문제 해결
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def get_article_content(url):
    """
    뉴스 기사의 전체 내용을 가져옵니다.

    Args:
        url: 뉴스 기사 URL

    Returns:
        str: 기사 전체 내용
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # 다양한 언론사의 기사 본문 셀렉터 시도
        selectors = [
            'article#dic_area',  # 네이버 뉴스
            'div#articleBody',   # 일반적인 패턴 1
            'div.article_body',  # 일반적인 패턴 2
            'div.article-body',  # 일반적인 패턴 3
            'div#article-view-content-div',  # 아시아타임즈 등
            'div.article_txt',   # 일부 언론사
            'div.news_body',     # 일부 언론사
            'article',           # 일반 article 태그
            'div.content',       # 일반 content
        ]

        content = None
        for selector in selectors:
            article_body = soup.select_one(selector)
            if article_body:
                # 불필요한 태그 제거
                for tag in article_body.select('script, style, iframe, ins, advertisement'):
                    tag.decompose()

                # 텍스트 추출
                content = article_body.get_text(separator=' ', strip=True)
                # 여러 공백을 하나로
                content = re.sub(r'\s+', ' ', content)

                # 충분한 길이의 내용이면 반환
                if content and len(content) > 100:
                    return content

        return None

    except Exception as e:
        return None

def summarize_text(text, max_sentences=3):
    """
    텍스트를 간단히 요약합니다 (핵심 문장 추출 방식)

    Args:
        text: 요약할 텍스트
        max_sentences: 최대 문장 수

    Returns:
        str: 요약된 텍스트
    """
    if not text:
        return "내용을 가져올 수 없습니다."

    # 문장 단위로 분리
    sentences = re.split(r'[.!?]\s+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]

    # 처음 max_sentences개 문장 반환
    summary = '. '.join(sentences[:max_sentences])
    if summary and not summary.endswith('.'):
        summary += '.'

    return summary

def get_naver_news(stock_name, num_news=3, filter_duplicate_press=True):
    """
    네이버 뉴스에서 종목 관련 최신 뉴스를 가져옵니다.

    Args:
        stock_name: 검색할 종목명
        num_news: 가져올 뉴스 개수 (기본값: 3)
        filter_duplicate_press: 같은 언론사 중복 제거 여부 (기본값: True)
    """
    # 네이버 뉴스 검색 URL
    encoded_name = quote(stock_name)
    url = f"https://search.naver.com/search.naver?where=news&query={encoded_name}&sort=1"  # sort=1: 최신순

    # HTTP 요청 헤더 설정
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        # 웹 페이지 요청
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        # HTML 파싱
        soup = BeautifulSoup(response.text, 'html.parser')

        # 뉴스 아이템 찾기 - 새로운 네이버 뉴스 구조
        news_containers = soup.select('div.api_subject_bx')

        if not news_containers:
            print(f"'{stock_name}' 관련 뉴스를 찾을 수 없습니다.")
            print(f"검색 결과가 없거나 네이버 페이지 구조가 변경되었을 수 있습니다.")
            return

        print(f"\n{'='*80}")
        print(f"🔍 [{stock_name}] 관련 최신 뉴스 {min(num_news, len(news_containers))}개")
        print(f"{'='*80}\n")

        # 최대 num_news개의 뉴스 출력
        count = 0
        seen_press = set()  # 이미 출력된 언론사를 추적
        max_search = min(len(news_containers), num_news * 5)  # 충분한 개수만큼 검색

        for i, container in enumerate(news_containers):
            if i >= max_search:  # 너무 많이 검색하지 않도록 제한
                break
            if count >= num_news:
                break

            # 제목
            title_elem = container.select_one('span.sds-comps-text-type-headline1')
            if not title_elem:
                continue

            # mark 태그 제거하고 텍스트만 추출
            title = title_elem.get_text(separator=' ', strip=True)

            # 링크
            link_elem = container.select_one('a[data-heatmap-target=".tit"]')
            link = link_elem.get('href', '') if link_elem else ''

            # 요약 (본문 일부) - 더 자세한 내용 추출
            summary_elem = container.select_one('span.sds-comps-text-type-body1')
            summary = summary_elem.get_text(separator=' ', strip=True) if summary_elem else ""

            # 추가 내용이 있다면 가져오기
            content_box = container.select_one('div.api_txt_lines')
            if content_box:
                additional_text = content_box.get_text(separator=' ', strip=True)
                if additional_text and additional_text not in summary:
                    summary = summary + " " + additional_text if summary else additional_text

            summary = summary.strip() if summary else "요약 없음"

            # 언론사
            press_elem = container.select_one('span.sds-comps-profile-info-title-text a span')
            press = press_elem.get_text().strip() if press_elem else "언론사 미상"

            # 같은 언론사 중복 체크 (옵션에 따라)
            if filter_duplicate_press:
                if press in seen_press:
                    continue
                seen_press.add(press)

            # 날짜/시간
            date_elem = container.select_one('div.L5DGaBaOQREOty6ebnsf span')
            date = date_elem.get_text().strip() if date_elem else "날짜 미상"

            count += 1

            # 전체 기사 내용 가져오기 시도
            print(f"[뉴스 {count}] 기사 내용을 가져오는 중...")
            full_content = get_article_content(link)

            # 출력
            print(f"\n[뉴스 {count}]")
            print(f"📰 제목: {title}")
            print(f"📅 날짜: {date}")
            print(f"🏢 언론사: {press}")

            # 전체 내용 또는 요약 출력
            if full_content and len(full_content) > len(summary):
                # 전체 내용을 요약
                article_summary = summarize_text(full_content, max_sentences=3)
                print(f"📝 AI 요약 (3문장): {article_summary}")
                print(f"📄 전체 내용 ({len(full_content)}자):")
                print(f"    {full_content[:500]}..." if len(full_content) > 500 else f"    {full_content}")
            else:
                # 네이버 요약 사용
                print(f"📝 뉴스 요약: {summary}")

            print(f"🔗 링크: {link}")
            print(f"{'-'*80}\n")

    except requests.exceptions.RequestException as e:
        print(f"오류 발생: 네이버 뉴스를 가져오는 중 문제가 발생했습니다.")
        print(f"상세 오류: {e}")
    except Exception as e:
        print(f"예상치 못한 오류 발생: {e}")

def main():
    """
    메인 함수
    """
    print("="*80)
    print("📈 네이버 종목 뉴스 검색 프로그램")
    print("="*80)

    while True:
        # 종목명 입력받기
        stock_name = input("\n검색할 종목명을 입력하세요 (종료: 'q' 또는 'quit'): ").strip()

        # 종료 조건
        if stock_name.lower() in ['q', 'quit', '종료']:
            print("\n프로그램을 종료합니다.")
            break

        # 빈 입력 체크
        if not stock_name:
            print("종목명을 입력해주세요.")
            continue

        # 뉴스 검색 및 출력
        get_naver_news(stock_name)

        # 추가 검색 여부
        continue_search = input("\n다른 종목을 검색하시겠습니까? (y/n): ").strip().lower()
        if continue_search not in ['y', 'yes', '예', 'ㅇ']:
            print("\n프로그램을 종료합니다.")
            break

if __name__ == "__main__":
    main()
