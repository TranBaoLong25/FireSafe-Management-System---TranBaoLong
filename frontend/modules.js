// Ghép FE của từng service vào 1 ứng dụng. Mỗi service thêm 1 dòng import file pages.js trong thư mục của mình.
import "./shared/js/home.js";        // Trang chủ (dùng chung) – Trần Bảo Long
import "./incident-gis/pages.js";    // incident-gis – Trần Bảo Long
// import "./auth/pages.js";         // auth – Huỳnh Thúy Hằng
// import "./facility/pages.js";     // facility – Huỳnh Trần Duy
// import "./equipment/pages.js";    // equipment – Phạm Ngọc Dưỡng
// import "./inspection/pages.js";   // inspection – Lê Văn Long
import "./shared/js/coming-soon.js"; // Giữ chỗ menu cho service chưa có FE (xóa dòng của mình trong file này khi xong)
