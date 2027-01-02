package com.example.shop.order;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class OrderServiceTest {

    private static final Long KHACH_A = 1L;
    private static final Long KHACH_B = 2L;

    private final OrderRepository orders = mock(OrderRepository.class);
    private final ProductRepository products = mock(ProductRepository.class);
    private final OrderService service = new OrderService(orders, products);

    @Test
    void huyDon_doiTrangThaiVaTraTonKho() {
        Order order = order(KHACH_A, OrderStatus.PENDING);

        service.cancel(10L, KHACH_A);

        assertEquals(OrderStatus.CANCELLED, order.getStatus());
        verify(products).increaseStock(7L, 3);
    }

    @Test
    void khongHuyDuocDonDaGiao() {
        order(KHACH_A, OrderStatus.SHIPPED);

        assertThrows(IllegalStateException.class, () -> service.cancel(10L, KHACH_A));
    }

    @Test
    void khongHuyDuocDonCuaNguoiKhac() {
        order(KHACH_B, OrderStatus.SHIPPED);

        assertThrows(RuntimeException.class, () -> service.cancel(10L, KHACH_A));
    }

    private Order order(Long ownerId, OrderStatus status) {
        Order order = new Order(10L, ownerId, status, List.of(new OrderItem(7L, 3)));
        when(orders.findByIdForUpdate(10L)).thenReturn(Optional.of(order));
        return order;
    }
}
