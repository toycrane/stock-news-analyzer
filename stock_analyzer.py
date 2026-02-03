# -*- coding: utf-8 -*-
from pykrx import stock
from datetime import datetime, timedelta
import pandas as pd
import sys
import io
import os

# Windows 인코딩 문제 해결
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def get_trading_days():
    """
    최근 거래일 2일을 가져옵니다 (오늘, 어제)
    """
    today = datetime.now()

    # 최근 10일 중에서 거래일 찾기
    for i in range(10):
        try:
            date = today - timedelta(days=i)
            date_str = date.strftime('%Y%m%d')

            # KOSPI 지수가 있는지 확인 (거래일인지 확인)
            test = stock.get_index_ohlcv(date_str, date_str, "1001")
            if not test.empty:
                today_date = date_str
                break
        except:
            continue

    # 어제 거래일 찾기
    for i in range(1, 10):
        try:
            date = today - timedelta(days=i)
            date_str = date.strftime('%Y%m%d')

            test = stock.get_index_ohlcv(date_str, date_str, "1001")
            if not test.empty and date_str != today_date:
                yesterday_date = date_str
                break
        except:
            continue

    return today_date, yesterday_date

def analyze_stocks():
    """
    조건에 맞는 종목을 분석합니다.

    조건:
    1. 어제 대비 종가 10% 이상 상승
    2. 어제 대비 고가 10% 이상 상승
    3. 거래대금 100억 이상
    4. 상한가 종목 (30% 상승)
    """
    print("="*100)
    print("📊 주식 분석 프로그램")
    print("="*100)
    print("\n데이터를 가져오는 중입니다. 잠시만 기다려주세요...\n")

    try:
        # 거래일 가져오기
        today_date, yesterday_date = get_trading_days()

        print(f"📅 분석 기준일: {today_date[:4]}-{today_date[4:6]}-{today_date[6:]}")
        print(f"📅 비교 기준일: {yesterday_date[:4]}-{yesterday_date[4:6]}-{yesterday_date[6:]}")
        print()

        # KOSPI와 KOSDAQ 전체 종목 리스트 가져오기
        print("종목 리스트를 가져오는 중...")
        tickers_kospi = stock.get_market_ticker_list(today_date, market="KOSPI")
        tickers_kosdaq = stock.get_market_ticker_list(today_date, market="KOSDAQ")
        all_tickers = list(set(tickers_kospi + tickers_kosdaq))  # 중복 제거

        print(f"총 {len(all_tickers)}개 종목 리스트 확보\n")

        # 시장별 OHLCV 데이터 가져오기
        print("KOSPI 시장 데이터를 가져오는 중...")
        df_kospi_today = stock.get_market_ohlcv_by_ticker(today_date, market="KOSPI")
        df_kospi_yesterday = stock.get_market_ohlcv_by_ticker(yesterday_date, market="KOSPI")

        print("KOSDAQ 시장 데이터를 가져오는 중...")
        df_kosdaq_today = stock.get_market_ohlcv_by_ticker(today_date, market="KOSDAQ")
        df_kosdaq_yesterday = stock.get_market_ohlcv_by_ticker(yesterday_date, market="KOSDAQ")

        # 데이터 합치기
        df_today = pd.concat([df_kospi_today, df_kosdaq_today])
        df_yesterday = pd.concat([df_kospi_yesterday, df_kosdaq_yesterday])

        print(f"\n총 {len(df_today)}개 종목을 분석합니다...\n")

        # 조건에 맞는 종목 저장
        rising_stocks = []
        upper_limit_stocks = []

        # 각 종목 분석
        for ticker in df_today.index:
            try:
                # 어제 데이터가 없으면 스킵
                if ticker not in df_yesterday.index:
                    continue

                # 오늘 데이터
                today_close = df_today.loc[ticker, '종가']
                today_high = df_today.loc[ticker, '고가']
                today_value = df_today.loc[ticker, '거래대금']

                # 어제 데이터
                yesterday_close = df_yesterday.loc[ticker, '종가']
                yesterday_high = df_yesterday.loc[ticker, '고가']

                # 0으로 나누기 방지
                if yesterday_close == 0 or yesterday_high == 0:
                    continue

                # 상승률 계산
                close_change_rate = ((today_close - yesterday_close) / yesterday_close) * 100
                high_change_rate = ((today_high - yesterday_high) / yesterday_high) * 100

                # 거래대금 (억 원 단위)
                value_in_billion = today_value / 100000000

                # 종목명
                stock_name = stock.get_market_ticker_name(ticker)

                # 조건 1, 2, 3: 종가 10% 이상, 고가 10% 이상, 거래대금 100억 이상
                if close_change_rate >= 10 and high_change_rate >= 10 and value_in_billion >= 100:
                    rising_stocks.append({
                        '종목코드': ticker,
                        '종목명': stock_name,
                        '현재가': f"{int(today_close):,}원",
                        '종가상승률': f"{close_change_rate:.2f}%",
                        '고가상승률': f"{high_change_rate:.2f}%",
                        '거래대금': f"{int(value_in_billion):,}억원"
                    })

                # 조건 4: 상한가 (29.5% 이상을 상한가로 간주)
                if close_change_rate >= 29.5:
                    upper_limit_stocks.append({
                        '종목코드': ticker,
                        '종목명': stock_name,
                        '현재가': f"{int(today_close):,}원",
                        '상승률': f"{close_change_rate:.2f}%",
                        '거래대금': f"{int(value_in_billion):,}억원"
                    })

            except Exception as e:
                continue

        print(f"✅ 분석 완료!\n")

        # 결과 출력
        print("="*100)
        print("📈 조건 1: 종가·고가 10% 이상 상승 & 거래대금 100억 이상")
        print("="*100)

        if rising_stocks:
            print(f"\n총 {len(rising_stocks)}개 종목 발견\n")
            for idx, stock_info in enumerate(rising_stocks, 1):
                print(f"[{idx}] {stock_info['종목명']} ({stock_info['종목코드']})")
                print(f"    💰 현재가: {stock_info['현재가']}")
                print(f"    📊 종가 상승률: {stock_info['종가상승률']}")
                print(f"    📈 고가 상승률: {stock_info['고가상승률']}")
                print(f"    💵 거래대금: {stock_info['거래대금']}")
                print("-" * 100)
        else:
            print("\n조건에 맞는 종목이 없습니다.\n")

        print("\n" + "="*100)
        print("🚀 조건 2: 상한가 종목")
        print("="*100)

        if upper_limit_stocks:
            print(f"\n총 {len(upper_limit_stocks)}개 종목 발견\n")
            for idx, stock_info in enumerate(upper_limit_stocks, 1):
                print(f"[{idx}] {stock_info['종목명']} ({stock_info['종목코드']})")
                print(f"    💰 현재가: {stock_info['현재가']}")
                print(f"    🚀 상승률: {stock_info['상승률']}")
                print(f"    💵 거래대금: {stock_info['거래대금']}")
                print("-" * 100)
        else:
            print("\n상한가 종목이 없습니다.\n")

        print("\n" + "="*100)

        # 결과 반환
        return today_date, rising_stocks, upper_limit_stocks

    except Exception as e:
        print(f"오류 발생: {e}")
        print("데이터를 가져오는 중 문제가 발생했습니다.")
        import traceback
        traceback.print_exc()
        return None, [], []

def save_to_excel(date_str, rising_stocks, upper_limit_stocks):
    """
    분석 결과를 엑셀 파일로 저장합니다.

    Args:
        date_str: 분석 날짜 (YYYYMMDD 형식)
        rising_stocks: 급등주 리스트
        upper_limit_stocks: 상한가 종목 리스트
    """
    try:
        # 날짜 포맷 변환
        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        filename = f"주식분석_{date_str}.xlsx"

        # 엑셀 파일 생성
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # 시트 1: 급등주
            if rising_stocks:
                df_rising = pd.DataFrame(rising_stocks)
                # 컬럼 순서 조정
                df_rising = df_rising[['종목코드', '종목명', '현재가', '종가상승률', '고가상승률', '거래대금']]
                df_rising.to_excel(writer, sheet_name='급등주', index=False)

                # 컬럼 너비 자동 조정
                worksheet = writer.sheets['급등주']
                for idx, col in enumerate(df_rising.columns):
                    max_length = max(
                        df_rising[col].astype(str).apply(len).max(),
                        len(col)
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = max_length + 2
            else:
                # 빈 데이터프레임 생성
                df_empty = pd.DataFrame(columns=['종목코드', '종목명', '현재가', '종가상승률', '고가상승률', '거래대금'])
                df_empty.to_excel(writer, sheet_name='급등주', index=False)

            # 시트 2: 상한가 종목
            if upper_limit_stocks:
                df_upper = pd.DataFrame(upper_limit_stocks)
                # 컬럼 순서 조정
                df_upper = df_upper[['종목코드', '종목명', '현재가', '상승률', '거래대금']]
                df_upper.to_excel(writer, sheet_name='상한가', index=False)

                # 컬럼 너비 자동 조정
                worksheet = writer.sheets['상한가']
                for idx, col in enumerate(df_upper.columns):
                    max_length = max(
                        df_upper[col].astype(str).apply(len).max(),
                        len(col)
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = max_length + 2
            else:
                # 빈 데이터프레임 생성
                df_empty = pd.DataFrame(columns=['종목코드', '종목명', '현재가', '상승률', '거래대금'])
                df_empty.to_excel(writer, sheet_name='상한가', index=False)

        print(f"\n✅ 엑셀 파일 저장 완료: {filename}")
        print(f"   - 급등주: {len(rising_stocks)}개")
        print(f"   - 상한가: {len(upper_limit_stocks)}개")

        return filename

    except Exception as e:
        print(f"\n❌ 엑셀 파일 저장 실패: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """
    메인 함수
    """
    # 주식 분석 실행
    date_str, rising_stocks, upper_limit_stocks = analyze_stocks()

    # 엑셀 파일로 저장
    if date_str:
        save_to_excel(date_str, rising_stocks, upper_limit_stocks)

    print("\n분석이 완료되었습니다!")

if __name__ == "__main__":
    main()
