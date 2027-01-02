package com.example.shop.log;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullAndEmptySource;
import org.junit.jupiter.params.provider.ValueSource;

class PhoneMaskTest {

    @Test
    void chiGiuBaKyTuCuoi() {
        assertEquals("***678", PhoneMask.mask("0912345678"));
    }

    @Test
    void bonKyTu_cheKyTuDau() {
        assertEquals("***234", PhoneMask.mask("1234"));
    }

    @ParameterizedTest
    @NullAndEmptySource
    @ValueSource(strings = {"1", "12", "123"})
    void quaNgan_cheHet(String phone) {
        assertEquals("***", PhoneMask.mask(phone));
    }
}
