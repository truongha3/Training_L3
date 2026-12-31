package com.example.export;

import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

@Service
public class ExportService {
    private static final Path DIR = Path.of("/var/laptopshop/exports");

    private final OrderSearch search;
    private final ExportRepository exports;
    private final Clock clock;

    public ExportService(OrderSearch search, ExportRepository exports, Clock clock) {
        this.search = search;
        this.exports = exports;
        this.clock = clock;
    }

    public Export create(Staff staff, SearchQuery q, String fileName) throws IOException {
        List<OrderRow> all = new ArrayList<>(); //@p4-memory
        int page = 1;
        List<OrderRow> rows;
        do {
            rows = search.search(staff, q.withPage(page, 100));
            all.addAll(rows);
            page++;
        } while (rows.size() == 100);

        Path file = DIR.resolve(fileName + ".csv"); //@p4-path
        PrintWriter out = new PrintWriter(new FileWriter(file.toFile(), StandardCharsets.UTF_8)); //@p4-close
        out.println("id,store,customer,phone,total,status");
        for (OrderRow r : all) {
            out.println(r.id() + "," + r.storeId() + "," + quote(r.customerName()) + "," + mask(r.phone()) + "," + r.total() + "," + r.status());
        }
        out.close();
        return exports.save(new Export(staff.id(), file.toString(), clock.instant()));
    }

    static String quote(String value) {
        if (value.contains(",") || value.contains("\"") || value.contains("\n")) {
            return "\"" + value + "\""; //@p4-quote
        }
        return value; //@p4-formula
    }

    static String mask(String phone) {
        return "*".repeat(phone.length() - 3) + phone.substring(phone.length() - 3);
    }

    public byte[] download(Staff staff, long exportId) throws IOException {
        Export export = exports.findById(exportId).orElseThrow(() -> new NotFound("Không có file")); //@p4-owner
        return Files.readAllBytes(Path.of(export.getPath()));
    }

    @Scheduled(fixedDelay = 3_600_000)
    public void cleanUp() throws IOException {
        for (Export e : exports.findAll()) {
            if (Duration.between(e.getCreatedAt(), clock.instant()).toDays() > 1) { //@p4-24h
                Files.delete(Path.of(e.getPath()));
                exports.delete(e);
            }
        }
    }
}
