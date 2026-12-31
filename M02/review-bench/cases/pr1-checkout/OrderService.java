package com.example.order;

import java.time.Clock;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {
    private static final Logger log = LoggerFactory.getLogger(OrderService.class);
    private static final long FREE_SHIP_FROM = 2_000_000;
    private static final long SHIP_FEE = 30_000;

    private final OrderRepository orders;
    private final ProductRepository products;
    private final CouponRepository coupons;
    private final MailClient mail;
    private final Clock clock;

    public OrderService(OrderRepository orders, ProductRepository products, CouponRepository coupons,
                        MailClient mail, Clock clock) {
        this.orders = orders;
        this.products = products;
        this.coupons = coupons;
        this.mail = mail;
        this.clock = clock;
    }

    @Transactional
    public Order place(long customerId, PlaceOrderRequest req) {
        Optional<Order> existing = orders.findByRequestId(req.requestId()); //@p1-idem
        if (existing.isPresent()) {
            return existing.get();
        }
        if (req.lines().isEmpty() || req.lines().size() > 20) {
            throw new BadRequest("Đơn phải có từ 1 đến 20 dòng");
        }
        List<OrderLine> lines = new ArrayList<>();
        long goods = 0;
        for (LineRequest l : req.lines()) {
            if (l.quantity() > 5) { //@p1-qty
                throw new BadRequest("Mỗi dòng tối đa 5 sản phẩm");
            }
            Product p = products.findById(l.productId()).orElseThrow(() -> new BadRequest("Không có sản phẩm"));
            if (p.getStock() < l.quantity()) { //@p1-stock
                throw new OutOfStock(p.getId());
            }
            p.setStock(p.getStock() - l.quantity());
            products.save(p);
            lines.add(new OrderLine(p.getId(), l.quantity(), p.getPrice()));
            goods += p.getPrice() * l.quantity();
        }

        long discount = 0;
        if (req.couponCode() != null) {
            Coupon c = coupons.findByCode(req.couponCode()).orElseThrow(() -> new BadRequest("Mã không tồn tại"));
            LocalDate today = LocalDate.now(clock);
            if (!today.isBefore(c.getExpiresOn())) { //@p1-expire
                throw new BadRequest("Mã đã hết hạn");
            }
            if (orders.existsByCustomerIdAndCouponCode(customerId, c.getCode())) {
                throw new BadRequest("Mã đã được dùng");
            }
            discount = Math.min(goods, goods * c.getPercent() / 100);
        }

        long ship = goods >= FREE_SHIP_FROM ? 0 : SHIP_FEE; //@p1-ship
        Order order = new Order(customerId, req.requestId(), lines, goods - discount + ship, req.couponCode());
        order.setPhone(req.phone());
        order.setAddress(req.address());
        orders.save(order);
        log.info("Đã tạo đơn {} cho {} giao tới {}", order.getId(), req.phone(), req.address()); //@p1-pii
        mail.sendConfirmation(order); //@p1-mail
        return order;
    }

    @Transactional
    public void cancel(long customerId, long orderId) {
        Order order = orders.findById(orderId).orElseThrow(() -> new NotFound("Không có đơn"));
        if (order.getCustomerId() != customerId) {
            throw new NotFound("Không có đơn");
        }
        if (order.getStatus() == OrderStatus.SHIPPED) {
            throw new BadRequest("Đơn đã giao cho vận chuyển");
        }
        order.setStatus(OrderStatus.CANCELLED); //@p1-cancel
        for (OrderLine l : order.getLines()) {
            products.addStock(l.productId(), l.quantity());
        }
        orders.save(order);
    }

    @Transactional(readOnly = true)
    public Order get(long orderId) { //@p1-idor
        return orders.findById(orderId).orElseThrow(() -> new NotFound("Không có đơn"));
    }
}
