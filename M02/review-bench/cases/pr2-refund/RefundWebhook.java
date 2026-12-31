package com.example.refund;

import java.nio.charset.StandardCharsets;
import java.util.HexFormat;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
public class RefundWebhook {
    private static final String SECRET = "whsec_demo_9f2c7a11"; //@p2-secret

    private final RefundRepository refunds;
    private final LedgerRepository ledger;

    public RefundWebhook(RefundRepository refunds, LedgerRepository ledger) {
        this.refunds = refunds;
        this.ledger = ledger;
    }

    @PostMapping("/webhooks/refund")
    public ResponseEntity<Void> receive(@RequestHeader("X-Signature") String signature, @RequestBody String body) throws Exception {
        RefundEvent event = RefundEvent.parse(body);
        Refund refund = refunds.findByGatewayRef(event.reference()).orElseThrow();
        if (event.succeeded()) {
            ledger.save(new LedgerEntry(refund.getOrderId(), -refund.getAmount())); //@p2-replay
            refund.setStatus(RefundStatus.DONE);
        } else {
            refund.setStatus(RefundStatus.FAILED);
        }
        if (!sign(body).equals(signature)) { //@p2-sign
            return ResponseEntity.status(401).build();
        }
        refunds.save(refund);
        return ResponseEntity.ok().build();
    }

    private static String sign(String body) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(SECRET.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        return HexFormat.of().formatHex(mac.doFinal(body.getBytes(StandardCharsets.UTF_8)));
    }
}
