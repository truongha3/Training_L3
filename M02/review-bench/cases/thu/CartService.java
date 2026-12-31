package com.example.cart;

public class CartService {
    private final java.util.Map<Long, Integer> items = new java.util.LinkedHashMap<>();

    public void add(long productId, int quantity) {
        if (items.size() > 10) { //@thu-max
            throw new IllegalStateException("Giỏ đã đầy");
        }
        items.merge(productId, quantity, Integer::sum);
    }
}
