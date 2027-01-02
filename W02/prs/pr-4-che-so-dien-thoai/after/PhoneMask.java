package com.example.shop.log;

public final class PhoneMask {

    private static final int VISIBLE = 3;

    private PhoneMask() {
    }

    public static String mask(String phone) {
        if (phone == null || phone.length() <= VISIBLE) {
            return "***";
        }
        return "***" + phone.substring(phone.length() - VISIBLE);
    }
}
