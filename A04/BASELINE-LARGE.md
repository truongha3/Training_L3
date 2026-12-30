# Workflow cố định so với agent trên repo lớn

Sinh bằng `baseline_large.py`. Repo giả lập 911 file, 725672 ký tự. 8 case, 3 lần mỗi case, model haiku, tối đa 200000 token mỗi lần chạy. Luật thắng thua chốt trước khi chạy, ghi ở đầu script.

| Cách làm | Đúng | pass^3 | Lỗi hạ tầng | Lượt gọi model TB | Token TB | Giây TB | USD TB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| workflow | 15/24 | 3/8 | 0/24 | 3.8 | 140448 | 101.4 | 0.0341 |
| agent | 9/24 | 2/8 | 0/24 | 19.9 | 183491 | 98.8 | 0.0381 |

Theo luật đã chốt: **chưa kết luận được là agent hơn workflow** (workflow 62%, agent 38%).

| Case | Workflow | Dừng | Agent | Dừng |
| --- | --- | --- | --- | --- |
| l1-sau1-bien | 3/3 | completed, completed, completed | 3/3 | completed, completed, completed |
| l2-sau1-phi | 3/3 | completed, completed, completed | 2/3 | completed, completed, token_budget |
| l3-sau2-giam | 2/3 | completed, gate_failed, completed | 1/3 | completed, token_budget, token_budget |
| l4-sau2-tran | 2/3 | completed, completed, gate_failed | 0/3 | token_budget, token_budget, token_budget |
| l5-sau3-phi | 2/3 | completed, completed, gate_failed | 0/3 | token_budget, token_budget, token_budget |
| l6-ham-chung | 3/3 | completed, completed, completed | 3/3 | completed, completed, completed |
| l7-hai-loi | 0/3 | gate_failed, gate_failed, gate_failed | 0/3 | token_budget, token_budget, token_budget |
| l8-hai-loi-sau | 0/3 | gate_failed, gate_failed, gate_failed | 0/3 | token_budget, token_budget, token_budget |
