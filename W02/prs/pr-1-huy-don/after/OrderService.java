package com.example.shop.order;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {

    private final OrderRepository orders;
    private final ProductRepository products;

    public OrderService(OrderRepository orders, ProductRepository products) {
        this.orders = orders;
        this.products = products;
    }

    @Transactional
    public void cancel(Long orderId, Long userId) {
        Order order = orders.findByIdForUpdate(orderId)
                .orElseThrow(() -> new OrderNotFoundException(orderId));
        if (order.getStatus() != OrderStatus.PENDING) {
            throw new IllegalStateException("Chỉ hủy được đơn PENDING");
        }
        order.setStatus(OrderStatus.CANCELLED);
        order.setCancelledBy(userId);
        for (OrderItem item : order.getItems()) {
            products.increaseStock(item.getProductId(), item.getQuantity());
        }
    }
}
