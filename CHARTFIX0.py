import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# --- 1. Tải Dữ liệu ---

FILE_PATH = r'D:\PythonProject\analysis_1.xlsx'

try:
    df = pd.read_excel(FILE_PATH)
    REQUIRED_COLUMNS = ['Mã_Trạm', 'Khung_Giờ', 'Số_Lần_Mở_Cửa', 'Số_Lần_Đóng_Cửa']
    if not all(col in df.columns for col in REQUIRED_COLUMNS):
        print("Lỗi: File thiếu một trong các cột bắt buộc: Mã_Trạm, Khung_Giờ, Số_Lần_Mở_Cửa, Số_Lần_Đóng_Cửa.")
        exit()

    # Tiền xử lý
    df['Tổng_Lần_Hoạt_Động'] = df['Số_Lần_Mở_Cửa'] + df['Số_Lần_Đóng_Cửa']
    df['Khung_Giờ'] = df['Khung_Giờ'].astype(int)

except Exception as e:
    print(f"Lỗi khi đọc file hoặc xử lý cột: {e}")
    exit()

# --- 2.5. Lọc & Sắp xếp Trạm (ĐÃ THÊM LỌC SUM > 0) ---

# ✅ LOẠI BỎ LỌC: Bỏ qua MIN_TOTAL_ACTIVITY nhưng giữ lại tất cả các trạm
df_filtered = df.copy()
num_initial_stations = df_filtered['Mã_Trạm'].nunique()

# Tạo Pivot table
df_pivot = df_filtered.groupby(['Mã_Trạm', 'Khung_Giờ'])['Tổng_Lần_Hoạt_Động'].sum().unstack(fill_value=0)

# ⭐️ BƯỚC MỚI: Loại bỏ các trạm (dòng) có tổng hoạt động bằng 0
row_sums = df_pivot.sum(axis=1)
df_pivot = df_pivot[row_sums > 0]

# Sắp xếp các dòng (Mã_Trạm) theo tổng hoạt động giảm dần
station_order = df_pivot.sum(axis=1).sort_values(ascending=False).index
df_pivot = df_pivot.loc[station_order]

# Sắp xếp Khung_Giờ
df_pivot = df_pivot.sort_index(axis=1)

num_stations = len(df_pivot.index)
print(f"✅ Đã loại bỏ các trạm không hoạt động. {num_stations} / {num_initial_stations} trạm đang hoạt động sẽ được hiển thị.")

# --- 3. Vẽ Biểu đồ Heatmap (TẤT CẢ TRẠM CÓ HOẠT ĐỘNG) ---

# ✅ LOẠI BỎ GIỚI HẠN NHÃN: Sử dụng tất cả các nhãn
custom_labels = df_pivot.index.tolist() # Gán tất cả Mã_Trạm làm nhãn

# Thiết lập kích thước: TĂNG CHIỀU CAO RẤT LỚN (sẽ nhỏ hơn trước vì đã lọc trạm rỗng)
# Hệ số 1.5-2.0 là cần thiết cho nhãn không chồng chéo.
HEIGHT = num_stations * 1.5 + 2
plt.figure(figsize=(12, HEIGHT), dpi=150)

sns.heatmap(
    df_pivot,
    cmap="YlGnBu",
    annot=False,
    cbar_kws={'label': 'Tổng Số Lần Đóng/Mở Cửa (Tần suất hoạt động)'}
)


# Đặt nhãn cho các trục
plt.xlabel('Khung Giờ (Giờ, Trục Ox)', fontsize=14)
plt.ylabel('Mã Trạm (Sắp xếp theo hoạt động giảm dần, Trục Oy)', fontsize=14)
plt.title(f'Bản đồ nhiệt Tần suất Hoạt động của {num_stations} Trạm (Có hoạt động) theo Khung giờ (Dạng Ngang)',
          fontsize=16)

# Đặt nhãn trục Y: Tăng cỡ chữ để dễ đọc hơn, dựa vào HEIGHT lớn
plt.yticks(np.arange(num_stations) + 0.5, custom_labels, rotation=0, ha='right', fontsize=10)
plt.xticks(rotation=90)

plt.tight_layout()
plt.show()