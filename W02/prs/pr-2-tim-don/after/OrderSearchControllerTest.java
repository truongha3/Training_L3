package com.example.shop.admin;

import static org.hamcrest.Matchers.hasSize;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.jdbc.Sql;
import org.springframework.test.web.servlet.MockMvc;

/** 25-don.sql: 25 đơn của người nhận "An", tổng tiền khác nhau. */
@SpringBootTest
@AutoConfigureMockMvc
@Sql("/25-don.sql")
class OrderSearchControllerTest {

    @Autowired
    private MockMvc mvc;

    @Test
    @WithMockUser(roles = "ADMIN")
    void moiTrang20Don() throws Exception {
        mvc.perform(get("/admin/orders?receiver=An")).andExpect(jsonPath("$", hasSize(20)));
        mvc.perform(get("/admin/orders?receiver=An&page=1")).andExpect(jsonPath("$", hasSize(5)));
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void sapXepTheoTongTien() throws Exception {
        mvc.perform(get("/admin/orders?receiver=An&sort=total")).andExpect(status().isOk());
    }

    @Test
    @WithMockUser(roles = "ADMIN")
    void sortKhongHopLe_tra400() throws Exception {
        mvc.perform(get("/admin/orders?receiver=An&sort=password")).andExpect(status().isBadRequest());
    }

    @Test
    @WithMockUser(roles = "CUSTOMER")
    void khachThuong_biTuChoi() throws Exception {
        mvc.perform(get("/admin/orders?receiver=An")).andExpect(status().isForbidden());
    }
}
