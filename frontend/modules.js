// Ghép FE của từng service vào 1 ứng dụng: mỗi service tạo thư mục frontend/<service>/pages.js rồi thêm 1 dòng import ở đây.
import "./shared/js/home.js";       // Trang chủ (dùng chung)
import "./auth/pages.js";           // FE auth – Huỳnh Thúy Hằng
import "./incident-gis/pages.js";   // FE incident-gis – Trần Bảo Long
import "./facility/pages.js";        // FE facility – Huỳnh Trần Duy
import "./equipment/pages.js";    // FE equipment – Phạm Ngọc Dưỡng 
import "./inspection/pages.js";   // inspection – Lê Văn Long