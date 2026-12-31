package com.example.order;

import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/orders")
public class OrderController {
    private final OrderService service;

    public OrderController(OrderService service) {
        this.service = service;
    }

    @PostMapping
    public ResponseEntity<Order> place(@AuthenticationPrincipal CustomerUser user, @Valid @RequestBody PlaceOrderRequest req) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.place(user.id(), req));
    }

    @GetMapping("/{id}")
    public Order get(@AuthenticationPrincipal CustomerUser user, @PathVariable long id) {
        return service.get(id);
    }

    @PostMapping("/{id}/cancel")
    public void cancel(@AuthenticationPrincipal CustomerUser user, @PathVariable long id) {
        service.cancel(user.id(), id);
    }
}
