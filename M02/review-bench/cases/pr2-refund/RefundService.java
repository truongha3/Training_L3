package com.example.refund;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class RefundService {
    private static final Logger log = LoggerFactory.getLogger(RefundService.class);
    private static final long APPROVAL_FROM = 5_000_000;
    private static final int MAX_TRIES = 3;

    private final RefundRepository refunds;
    private final PaidOrderRepository orders;
    private final PaymentGateway gateway;
    private final Clock clock;

    public RefundService(RefundRepository refunds, PaidOrderRepository orders, PaymentGateway gateway, Clock clock) {
        this.refunds = refunds;
        this.orders = orders;
        this.gateway = gateway;
        this.clock = clock;
    }

    @Transactional
    public Refund request(long staffId, long orderId, long amount) {
        PaidOrder order = orders.findByIdForUpdate(orderId).orElseThrow(() -> new NotFound("Không có đơn"));
        if (order.getStatus() != OrderStatus.DELIVERED) {
            throw new BadRequest("Đơn chưa giao");
        }
        if (Duration.between(order.getCreatedAt(), clock.instant()).toDays() > 7) { //@p2-window
            throw new BadRequest("Quá hạn hoàn tiền");
        }
        long refunded = refunds.findByOrderId(orderId).stream()
                .filter(r -> r.getStatus() == RefundStatus.DONE) //@p2-pending
                .mapToLong(Refund::getAmount).sum();
        if (refunded + amount > order.getPaidAmount()) { //@p2-negative
            throw new BadRequest("Vượt số tiền đã trả");
        }
        Refund refund = new Refund(orderId, staffId, amount);
        refund.setStatus(amount > APPROVAL_FROM ? RefundStatus.WAITING_APPROVAL : RefundStatus.READY); //@p2-approval
        return refunds.save(refund);
    }

    @Transactional
    public void approve(long managerId, long refundId) { //@p2-self
        Refund refund = refunds.findById(refundId).orElseThrow(() -> new NotFound("Không có yêu cầu"));
        if (refund.getStatus() != RefundStatus.WAITING_APPROVAL) {
            throw new BadRequest("Yêu cầu không chờ duyệt");
        }
        refund.setApprovedBy(managerId);
        refund.setStatus(RefundStatus.READY);
        refunds.save(refund);
    }

    /** Chạy mỗi phút bởi scheduler. */
    public void processReady() {
        List<Refund> ready = refunds.findByStatus(RefundStatus.READY);
        for (Refund refund : ready) {
            process(refund);
        }
    }

    private void process(Refund refund) {
        PaidOrder order = orders.findById(refund.getOrderId()).orElseThrow();
        for (int i = 0; i <= MAX_TRIES; i++) { //@p2-tries
            try {
                String key = UUID.randomUUID().toString(); //@p2-key
                GatewayResult result = gateway.refund(order.getPaymentId(), refund.getAmount(), key);
                log.info("Hoàn {} cho thẻ {}: {}", refund.getAmount(), order.getCardNumber(), result.code()); //@p2-card
                refund.setGatewayRef(result.reference());
                refund.setStatus(RefundStatus.DONE); //@p2-result
                refund.setDoneAt(Instant.now(clock));
                refunds.save(refund);
                return;
            } catch (GatewayException e) {
                log.warn("Hoàn {} lỗi lần {}", refund.getId(), i, e);
            }
        }
        refund.setStatus(RefundStatus.FAILED);
        refunds.save(refund);
    }

    /** Tiền hoàn cho một phần đơn, theo tỷ lệ tiền hàng. */
    public long proportional(long paid, long lineTotal, long goodsTotal) {
        return Math.round((double) paid * lineTotal / goodsTotal); //@p2-round
    }
}
