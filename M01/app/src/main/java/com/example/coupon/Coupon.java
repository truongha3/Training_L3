package com.example.coupon;

import java.time.LocalDate;

/** value là phần trăm khi type là PERCENT, là số tiền (đồng) khi type là FIXED. */
public record Coupon(Type type, long value, long minOrder, LocalDate expiresOn) {

    public enum Type { PERCENT, FIXED }
}
