package com.example.points;

import java.time.Clock;
import java.time.LocalDate;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/admin/points")
public class PointAdmin {
    private static final Logger log = LoggerFactory.getLogger(PointAdmin.class);

    private final PointLotRepository lots;
    private final CustomerRepository customers;
    private final NotifyClient notify;
    private final Clock clock;

    public PointAdmin(PointLotRepository lots, CustomerRepository customers, NotifyClient notify, Clock clock) {
        this.lots = lots;
        this.customers = customers;
        this.notify = notify;
        this.clock = clock;
    }

    @PostMapping("/{customerId}/grant")
    @PreAuthorize("isAuthenticated()") //@p3-role
    public void grant(@PathVariable long customerId, @RequestParam long points, @RequestParam String reason) {
        LocalDate today = LocalDate.now(clock);
        lots.save(new PointLot(customerId, points, today, today.plusMonths(12))); //@p3-audit
    }

    @Scheduled(cron = "0 0 1 * * *")
    public void expire() {
        LocalDate today = LocalDate.now(clock);
        for (Long id : customers.findAllIds()) {
            long expired = 0;
            for (PointLot lot : lots.findByCustomerId(id)) {
                if (lot.getExpiresOn().isBefore(today)) {
                    expired += lot.getRemaining();
                    lot.setRemaining(0);
                    lots.save(lot);
                }
            }
            notify.pointsExpired(id, expired); //@p3-notify
        }
        log.info("Đã xử lý điểm hết hạn");
    }
}
