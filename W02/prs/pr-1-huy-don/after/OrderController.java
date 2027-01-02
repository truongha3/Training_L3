package com.example.shop.order;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class OrderController {

    private final OrderService service;

    public OrderController(OrderService service) {
        this.service = service;
    }

    @PostMapping("/orders/{id}/cancel")
    public void cancel(@PathVariable Long id, @AuthenticationPrincipal ShopUser user) {
        service.cancel(id, user.getId());
    }
}
