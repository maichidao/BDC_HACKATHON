import pandas as pd
import numpy as np
import os
from datetime import date, timedelta

# --- 1. Cài đặt các tham số và Tải dữ liệu TĨNH (Trạm) ---

# Đường dẫn GỐC của các file GPS thô. Chỉ giữ lại phần đường dẫn thư mục.
RAW_DATA_PATH = r'E:\BDC HACKATHON\BDC_30_routes_April_2025\raw_GPS'

# Đường dẫn 2 file dữ liệu Trạm xe buýt (CSV) - Dùng cả hai file
STOPS_GO_FILE = r'E:\BDC HACKATHON\BDC_30_routes_April_2025\HCMC_bus_routes\1\stops_by_var.csv'
STOPS_REV_FILE = r'E:\BDC HACKATHON\BDC_30_routes_April_2025\HCMC_bus_routes\1\rev_stops_by_var.csv'

# Tên file Excel KẾT QUẢ TỔNG HỢP 30 NGÀY
OUTPUT_FILE = 'analysis_1.xlsx'

# Độ chính xác làm tròn cho Lng/Lat
ROUND_DECIMALS = 5


def load_and_preprocess_stops_data():
    """Tải và tiền xử lý dữ liệu trạm xe buýt (Tĩnh)"""
    try:
        df_stops_go = pd.read_csv(STOPS_GO_FILE)
        df_stops_rev = pd.read_csv(STOPS_REV_FILE)
        df_stops = pd.concat([df_stops_go, df_stops_rev], ignore_index=True)

        # Tiền xử lý dữ liệu trạm (như Mục 4 cũ)
        df_stops = df_stops.rename(columns={
            'Code': 'station_code',
            'Lng': 'Lng_Stop',
            'Lat': 'Lat_Stop',
        })

        df_stops['Lng_Stop'] = pd.to_numeric(df_stops['Lng_Stop'], errors='coerce')
        df_stops['Lat_Stop'] = pd.to_numeric(df_stops['Lat_Stop'], errors='coerce')

        df_stops['lng_R'] = df_stops['Lng_Stop'].round(ROUND_DECIMALS)
        df_stops['lat_R'] = df_stops['Lat_Stop'].round(ROUND_DECIMALS)

        # Gom nhóm trạm theo vị trí và tuyến
        df_stops_unique = df_stops.groupby(['lng_R', 'lat_R']).agg(
            station_code=('station_code', 'first'),
            Routes=('Routes', lambda x: ' | '.join(x.astype(str).unique()))
        ).reset_index()

        return df_stops_unique

    except FileNotFoundError as e:
        print(f"Lỗi: Không tìm thấy file dữ liệu trạm. Hãy kiểm tra lại đường dẫn: {e.filename}")
        exit()
    except Exception as e:
        print(f"Lỗi khi tiền xử lý dữ liệu trạm: {e}")
        exit()


def process_single_day(day_date_str, df_stops_unique):
    """Xử lý dữ liệu GPS thô cho một ngày cụ thể."""

    # Tạo đường dẫn file thô dựa trên ngày tháng
    RAW_DATA_FILE = os.path.join(RAW_DATA_PATH, f"anonymized_raw_{day_date_str}.csv")

    try:
        # Đọc dữ liệu thô (Raw data) từ CSV
        df_raw = pd.read_csv(RAW_DATA_FILE)
    except FileNotFoundError:
        print(f"   [Bỏ qua] Không tìm thấy file cho ngày {day_date_str}")
        return None
    except Exception as e:
        print(f"   [Lỗi] Không thể đọc file cho ngày {day_date_str}: {e}")
        return None

    # --- 2. Tiền xử lý Dữ liệu thô (df_raw) ---
    df_raw['datetime'] = pd.to_datetime(df_raw['datetime'])
    df_raw['lng'] = pd.to_numeric(df_raw['lng'], errors='coerce')
    df_raw['lat'] = pd.to_numeric(df_raw['lat'], errors='coerce')

    df_raw['hour'] = df_raw['datetime'].dt.hour
    df_raw['lng_R'] = df_raw['lng'].round(ROUND_DECIMALS)
    df_raw['lat_R'] = df_raw['lat'].round(ROUND_DECIMALS)

    # Chuyển đổi 'TRUE' thành 1 và các giá trị khác thành 0
    df_raw['door_up_count'] = np.where(df_raw['door_up'].astype(str).str.upper() == 'TRUE', 1, 0)
    df_raw['door_down_count'] = np.where(df_raw['door_down'].astype(str).str.upper() == 'TRUE', 1, 0)

    # --- 3. Đếm số lượng Đóng/Mở cửa theo Khung giờ và Vị trí ---
    df_hourly_counts = df_raw.groupby(['lng_R', 'lat_R', 'hour']).agg(
        total_door_up=('door_up_count', 'sum'),
        total_door_down=('door_down_count', 'sum')
    ).reset_index()

    # --- 4. Ghép dữ liệu ---
    df_result_matched = pd.merge(
        df_hourly_counts,
        df_stops_unique,
        on=['lng_R', 'lat_R'],
        how='left'
    )
    df_result_matched = df_result_matched[df_result_matched['station_code'].notna()]

    # --- 5. Chuẩn bị DataFrame cuối cùng ---
    df_final = df_result_matched.copy()
    df_final['Ngày'] = day_date_str  # Thêm cột Ngày

    final_columns = [
        'Ngày',  # Đưa cột Ngày lên đầu
        'station_code',
        'lng_R',
        'lat_R',
        'hour',
        'total_door_up',
        'total_door_down',
        'Routes'
    ]

    return df_final[final_columns]


# =========================================================================
# === CHƯƠNG TRÌNH CHÍNH (MAIN EXECUTION) ===
# =========================================================================

if __name__ == '__main__':
    print("--- BẮT ĐẦU PHÂN TÍCH TỰ ĐỘNG DỮ LIỆU GPS 30 NGÀY ---")

    # Tải và xử lý dữ liệu trạm tĩnh một lần
    df_stops_unique = load_and_preprocess_stops_data()

    all_days_results = []

    # Thiết lập phạm vi ngày (Tháng 4 năm 2025)
    start_date = date(2025, 4, 1)
    end_date = date(2025, 4, 30)

    # Lặp qua tất cả các ngày từ 1 đến 30
    current_date = start_date
    while current_date <= end_date:
        day_date_str = current_date.strftime('%Y-%m-%d')
        print(f"-> Đang xử lý ngày: {day_date_str}")

        # Xử lý dữ liệu của ngày hiện tại
        daily_result = process_single_day(day_date_str, df_stops_unique)

        if daily_result is not None:
            all_days_results.append(daily_result)

        current_date += timedelta(days=1)

    print("\n--- HOÀN TẤT XỬ LÝ CÁC FILE RIÊNG LẺ ---")

    # --- 6. Tổng hợp Kết quả và Xuất file ---
    if all_days_results:
        # Gộp tất cả kết quả 30 ngày thành một DataFrame duy nhất
        final_aggregated_df = pd.concat(all_days_results, ignore_index=True)

        # Đổi tên cột cho kết quả cuối cùng
        final_aggregated_df = final_aggregated_df.rename(columns={
            'station_code': 'Mã_Trạm',
            'lng_R': 'Kinh_Độ_Tròn',
            'lat_R': 'Vĩ_Độ_Tròn',
            'hour': 'Khung_Giờ',
            'total_door_up': 'Số_Lần_Mở_Cửa',
            'total_door_down': 'Số_Lần_Đóng_Cửa',
            'Routes': 'Các_Tuyến_Xe_Buýt',
            'Ngày': 'Ngày'
        })

        # Sắp xếp kết quả để dễ đọc
        final_aggregated_df = final_aggregated_df.sort_values(by=['Ngày', 'Mã_Trạm', 'Khung_Giờ'])

        try:
            # Xuất kết quả ra file Excel (.xlsx)
            final_aggregated_df.to_excel(OUTPUT_FILE, index=False)
            print(f"\n✅ Đã xuất DỮ LIỆU TỔNG HỢP 30 NGÀY thành công ra file: {OUTPUT_FILE}")
            print("Vui lòng kiểm tra file này trong thư mục chạy code.")

        except ImportError:
            print("\n⚠️ Lỗi: Thư viện 'openpyxl' bị thiếu. Vui lòng cài đặt bằng lệnh: pip install openpyxl")

        except PermissionError:
            print(
                f"\n⚠️ Lỗi GHI FILE: Permission denied. File {OUTPUT_FILE} có thể đang được mở. Vui lòng đóng file và chạy lại với quyền Admin.")

        except Exception as e:
            print(f"\n⚠️ Đã xảy ra lỗi khi xuất file tổng hợp: {e}")
    else:
        print("Không tìm thấy dữ liệu hợp lệ nào để tổng hợp.")