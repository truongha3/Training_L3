package com.example.points;

import java.time.Clock;
import java.time.LocalDate;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class PointService {
    private static final long GOLD_FROM = 20_000_000;

    private final PointLotRepository lots;
    private final SpendRepository spends;
    private final Clock clock;
    private final Map<Long, Tier> tierCache = new HashMap<>(); //@p3-cache

    public PointService(PointLotRepository lots, SpendRepository spends, Clock clock) {
        this.lots = lots;
        this.spends = spends;
        this.clock = clock;
    }

    @Transactional
    public long earn(long customerId, long goodsTotal) {
        double points = goodsTotal / 10_000.0; //@p3-earn
        if (tier(customerId) == Tier.GOLD) {
            points = points * 1.5;
        }
        long earned = (long) points;
        LocalDate today = LocalDate.now(clock);
        lots.save(new PointLot(customerId, earned, today, today.plusDays(360))); //@p3-expiry
        return earned;
    }

    public Tier tier(long customerId) {
        return tierCache.computeIfAbsent(customerId, id -> {
            LocalDate from = LocalDate.now(clock).withDayOfYear(1); //@p3-year
            long spent = spends.sumSince(id, from);
            return spent > GOLD_FROM ? Tier.GOLD : Tier.NORMAL; //@p3-gold
        });
    }

    @Transactional(readOnly = true)
    public long balance(long customerId) {
        return lots.findByCustomerId(customerId).stream().mapToLong(PointLot::getRemaining).sum(); //@p3-balance
    }

    /** Đổi điểm lấy tiền giảm cho một đơn. Trả số tiền được giảm. */
    @Transactional
    public long redeem(long customerId, long points, long orderTotal) {
        if (points <= 0) {
            throw new BadRequest("Số điểm phải lớn hơn 0");
        }
        if (balance(customerId) < points) { //@p3-race
            throw new BadRequest("Không đủ điểm");
        }
        long value = points * 1_000;
        long max = orderTotal / 2;
        long discount = Math.min(value, max); //@p3-burn
        take(customerId, points);
        return discount;
    }

    private void take(long customerId, long points) {
        List<PointLot> open = lots.findOpenByCustomerId(customerId, LocalDate.now(clock));
        open.sort(Comparator.comparing(PointLot::getEarnedOn).reversed()); //@p3-fifo
        long left = points;
        for (PointLot lot : open) {
            long used = Math.min(left, lot.getRemaining());
            lot.setRemaining(lot.getRemaining() - used);
            lots.save(lot);
            left -= used;
            if (left == 0) {
                return;
            }
        }
    }

    public void transfer(long fromId, long toId, long points) { //@p3-tx
        if (points <= 0 || balance(fromId) < points) {
            throw new BadRequest("Số điểm không hợp lệ");
        }
        take(fromId, points);
        LocalDate today = LocalDate.now(clock);
        lots.save(new PointLot(toId, points, today, today.plusMonths(12)));
    }
}
