# Deploy lên Render — bản trả phí (dùng thật cho quán)

> Muốn **0 đồng**: xem `docs/DEPLOY_FREE.md`. `render.yaml` ở gốc repo giờ là bản Free để demo; bản trả phí dưới đây nằm ở `deploy/render-paid.yaml`.

Cấu hình nằm trong `deploy/render-paid.yaml`: dịch vụ Docker, gói **Starter**, vùng Singapore, ổ đĩa bền vững 1 GB gắn ở `/var/data`.
Mọi dữ liệu quán ghi ra (CSDL, báo cáo chốt ca, ảnh chứng từ, checkpoint LangGraph, nhật ký audit) nằm trên ổ đĩa này nên không mất khi deploy lại.

## Lần đầu

1. Render → **New → Blueprint** → chọn repo `Quang20040/AI-Agent_mixue`, nhánh `fix/quality-improvement`, ô **Blueprint Path** nhập `deploy/render-paid.yaml`.
2. Nhập các biến bí mật Render hỏi:
   - `OWNER_USERNAME`: tên đăng nhập chủ quán (3–30 ký tự chữ thường/số/gạch dưới), ví dụ `chuquan`.
   - `OWNER_FULL_NAME`: tên hiển thị.
   - `OWNER_INITIAL_PASSWORD`: mật khẩu tạm 12–128 ký tự. Lần đăng nhập đầu sẽ bắt buộc đổi.
   - `GEMINI_API_KEY`: khóa Gemini để đọc ảnh chứng từ. Không có thì để trống và đổi `LLM_ENABLED` thành `false` (Agent chạy luật offline, OCR báo chưa bật).
3. **Apply**. Lần build đầu mất vài phút. Khi trạng thái là *Live*, mở URL `https://<tên-dịch-vụ>.onrender.com`.
4. Đăng nhập bằng tài khoản chủ quán → đổi mật khẩu → vào **Quản lý nhân viên** tạo tài khoản cho nhân viên.
5. Sau khi đã đổi mật khẩu, có thể xóa `OWNER_INITIAL_PASSWORD` khỏi Environment (lần khởi động sau sẽ báo `Owner bootstrap: SKIPPED`).

## Những lần sau

- Mỗi lần merge vào `fix/quality-improvement`, Render chờ CI (test + Docker smoke) pass rồi mới tự deploy (`autoDeployTrigger: checksPass`); CI lỗi thì bản đang chạy giữ nguyên. Dữ liệu trên `/var/data` được giữ nguyên.
- Nhật ký khởi động có một dòng `Owner bootstrap: …`:
  `PROVISIONED` (vừa tạo), `EXISTS` (đã có, không đụng mật khẩu), `SKIPPED` (không cấu hình), `WEAK_PASSWORD` / `INVALID_USERNAME` (cần sửa biến).

## An toàn

- `APP_ENV=production`: tắt nút đăng nhập nhanh và từ chối mọi mật khẩu demo `123` / `123456`.
- Ảnh chứng từ chỉ được gửi tới Gemini khi `ALLOW_EXTERNAL_DATA_TRANSFER=true`.
- Sao lưu: tab **Disks** của dịch vụ trên Render có snapshot hằng ngày; có thể tải bản sao bằng `scripts/backup_restore.py` qua Shell.

## Kiểm chứng trước khi deploy

Job CI `docker-production-smoke` build đúng image này và chạy như Render (ổ đĩa thuộc root, chế độ production):
kiểm tra health, dữ liệu nằm trên ổ đĩa, tiến trình chạy bằng `appuser`, và khởi động lại không ghi đè mật khẩu chủ quán.

## Trần chi phí AI (đặt trên Render → Environment, không cần sửa code)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `LLM_DAILY_BUDGET_USD` | `3.0` | Tổng chi phí AI tối đa mỗi ngày của cả cửa hàng (giá niêm yết, USD). Vượt thì trợ lý và đọc ảnh tạm nghỉ đến ngày mai, nhập tay vẫn dùng được. `0` = không giới hạn. |
| `LLM_CHAT_PER_USER_DAY` | `80` | Số câu hỏi trợ lý tối đa mỗi tài khoản mỗi ngày. Quản lý không bị giới hạn số câu (vẫn chịu trần chi phí chung). `0` = không giới hạn. |

Chi phí đang dùng xem ở trang kỹ thuật AI (bảng chi phí theo ngày). Nên đặt thêm trần chi tiêu hằng tháng trong Google AI Studio.
Mật khẩu mới được băm PBKDF2 600.000 vòng; mật khẩu cũ tự được nâng cấp ở lần đăng nhập thành công kế tiếp (`PBKDF2_ITERATIONS` chỉ dùng để chỉnh khi cần).
