import com.example.coupon.Coupon;
import com.example.coupon.CouponService;
import java.time.LocalDate;

/** Gọi CouponService thật cho từng ví dụ trong docs/API.md. Mỗi tham số: loại,giá trị,tối thiểu,tổng,hết hạn,ngày dùng. */
class CallDiscount {
    public static void main(String[] args) {
        for (String arg : args) {
            String[] c = arg.split(",");
            Coupon coupon = new Coupon(Coupon.Type.valueOf(c[0]), Long.parseLong(c[1]), Long.parseLong(c[2]), LocalDate.parse(c[4]));
            try {
                System.out.println(new CouponService().discount(coupon, Long.parseLong(c[3]), LocalDate.parse(c[5])));
            } catch (RuntimeException e) {
                System.out.println(e.getClass().getSimpleName());
            }
        }
    }
}
