package com.example.shop.admin;

import jakarta.validation.constraints.Min;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@Validated
@PreAuthorize("hasRole('ADMIN')")
public class OrderSearchController {

    private static final List<String> SORTS = List.of("created_at", "total");

    private final OrderSearch search;

    public OrderSearchController(OrderSearch search) {
        this.search = search;
    }

    @GetMapping("/admin/orders")
    public List<OrderRow> list(@RequestParam String receiver,
                               @RequestParam(defaultValue = "created_at") String sort,
                               @RequestParam(defaultValue = "0") @Min(0) int page) {
        if (SORTS.stream().noneMatch(sort::startsWith)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "sort không hợp lệ");
        }
        return search.search(receiver, sort, page);
    }
}
