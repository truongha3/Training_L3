package com.example.shop.order;

public class PriceCalculator {

    public long discountedTotal(long total, int percent) {
        return total - total / 100 * percent;
    }

    public long averagePrice(long total, int quantity) {
        return total / quantity;
    }
}
