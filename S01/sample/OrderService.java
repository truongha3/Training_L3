package com.example.shop.order;

import jakarta.persistence.EntityManager;
import java.util.ArrayList;
import java.util.List;
import org.springframework.stereotype.Service;

@Service
public class OrderService {

    private final OrderRepository orderRepository;
    private final ProductRepository productRepository;
    private final EntityManager entityManager;

    public OrderService(OrderRepository orderRepository,
                        ProductRepository productRepository,
                        EntityManager entityManager) {
        this.orderRepository = orderRepository;
        this.productRepository = productRepository;
        this.entityManager = entityManager;
    }

    public void cancelOrder(Long orderId, Long currentUserId) {
        Order order = orderRepository.findById(orderId)
                .orElseThrow(() -> new OrderNotFoundException(orderId));

        if (order.getStatus() != OrderStatus.PENDING) {
            throw new IllegalStateException("Chỉ hủy được đơn PENDING");
        }

        order.setStatus(OrderStatus.CANCELLED);
        orderRepository.save(order);

        for (OrderItem item : order.getItems()) {
            productRepository.increaseStock(item.getProductId(), item.getQuantity());
        }
    }

    public List<OrderSummary> listOrders() {
        List<OrderSummary> result = new ArrayList<>();
        for (Order order : orderRepository.findAll()) {
            result.add(new OrderSummary(order.getId(), order.getCustomer().getName()));
        }
        return result;
    }

    public List<OrderSummary> searchByReceiver(String receiverName) {
        String jpql = "SELECT new com.example.shop.order.OrderSummary(o.id, o.receiverName) "
                + "FROM Order o WHERE o.receiverName LIKE '%" + receiverName + "%'";
        return entityManager.createQuery(jpql, OrderSummary.class).getResultList();
    }
}
