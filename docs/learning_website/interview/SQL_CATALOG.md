# SQL — 59 bài LeetCode

Metadata đối chiếu trang problem chính thức ngày **10/11/2026**. Tags và tiers là
curriculum tự biên soạn. Mở link để đọc full contract/constraints; chưa có nghĩa
đã submit Accepted hoặc có local judge cho bài LeetCode này.

Đọc [roadmap](ROADMAP.md) và [theory](README.md) trước. Core ưu tiên nền tảng;
extension học sau core; stretch tự chọn. Difficulty dưới đây là nhãn LeetCode,
không đồng nhất với thứ tự prerequisites của curriculum.

Bài có thể cho chọn nhiều SQL dialects; xem trang gốc. SQLite local chỉ chấm
bài tự biên soạn đã ghi rõ dialect. Không copy syntax MySQL/PostgreSQL vào
SQLite rồi coi đó là cùng runtime. [Window/frame theory](theory/S05_window_frames_time.md).

| ID / Bài gốc | Difficulty | Tier | Learning tags | Theory trước bài |
|---|---|---|---|---|
| [1757. Recyclable and Low Fat Products](https://leetcode.com/problems/recyclable-and-low-fat-products/) | Easy | core | `select`, `where`, `boolean-logic` | [S01](theory/S01_select_null.md) |
| [584. Find Customer Referee](https://leetcode.com/problems/find-customer-referee/) | Easy | core | `where`, `null`, `three-valued-logic` | [S01](theory/S01_select_null.md) |
| [595. Big Countries](https://leetcode.com/problems/big-countries/) | Easy | core | `select`, `where`, `boolean-logic` | [S01](theory/S01_select_null.md) |
| [1148. Article Views I](https://leetcode.com/problems/article-views-i/) | Easy | core | `distinct`, `where` | [S01](theory/S01_select_null.md) |
| [1683. Invalid Tweets](https://leetcode.com/problems/invalid-tweets/) | Easy | core | `string`, `where` | [S01](theory/S01_select_null.md) |
| [1378. Replace Employee ID With The Unique Identifier](https://leetcode.com/problems/replace-employee-id-with-the-unique-identifier/) | Easy | core | `left-join`, `null` | [S03](theory/S03_joins.md) |
| [1068. Product Sales Analysis I](https://leetcode.com/problems/product-sales-analysis-i/) | Easy | core | `inner-join`, `grain` | [S03](theory/S03_joins.md) |
| [1581. Customer Who Visited but Did Not Make Any Transactions](https://leetcode.com/problems/customer-who-visited-but-did-not-make-any-transactions/) | Easy | core | `anti-join`, `group-by` | [S03](theory/S03_joins.md) |
| [197. Rising Temperature](https://leetcode.com/problems/rising-temperature/) | Easy | core | `self-join`, `date`, `lag` | [S05](theory/S05_window_frames_time.md) |
| [1661. Average Time of Process per Machine](https://leetcode.com/problems/average-time-of-process-per-machine/) | Easy | core | `self-join`, `conditional-aggregation`, `avg` | [S02](theory/S02_aggregation.md) |
| [577. Employee Bonus](https://leetcode.com/problems/employee-bonus/) | Easy | core | `left-join`, `null`, `where` | [S03](theory/S03_joins.md) |
| [1280. Students and Examinations](https://leetcode.com/problems/students-and-examinations/) | Easy | core | `cross-join`, `left-join`, `count` | [S03](theory/S03_joins.md) |
| [570. Managers with at Least 5 Direct Reports](https://leetcode.com/problems/managers-with-at-least-5-direct-reports/) | Medium | core | `self-join`, `group-by`, `having` | [S03](theory/S03_joins.md) |
| [1934. Confirmation Rate](https://leetcode.com/problems/confirmation-rate/) | Medium | core | `conditional-aggregation`, `left-join`, `division` | [S02](theory/S02_aggregation.md) |
| [620. Not Boring Movies](https://leetcode.com/problems/not-boring-movies/) | Easy | core | `where`, `order-by`, `math` | [S01](theory/S01_select_null.md) |
| [1251. Average Selling Price](https://leetcode.com/problems/average-selling-price/) | Easy | core | `range-join`, `weighted-average`, `division` | [S02](theory/S02_aggregation.md) |
| [1075. Project Employees I](https://leetcode.com/problems/project-employees-i/) | Easy | core | `inner-join`, `group-by`, `avg` | [S02](theory/S02_aggregation.md) |
| [1633. Percentage of Users Attended a Contest](https://leetcode.com/problems/percentage-of-users-attended-a-contest/) | Easy | core | `group-by`, `distinct`, `division` | [S02](theory/S02_aggregation.md) |
| [1211. Queries Quality and Percentage](https://leetcode.com/problems/queries-quality-and-percentage/) | Easy | core | `conditional-aggregation`, `avg`, `division` | [S02](theory/S02_aggregation.md) |
| [1193. Monthly Transactions I](https://leetcode.com/problems/monthly-transactions-i/) | Medium | core | `date`, `group-by`, `conditional-aggregation` | [S02](theory/S02_aggregation.md) |
| [1174. Immediate Food Delivery II](https://leetcode.com/problems/immediate-food-delivery-ii/) | Medium | core | `first-row-per-group`, `conditional-aggregation`, `cte` | [S04](theory/S04_ranking_cte.md) |
| [550. Game Play Analysis IV](https://leetcode.com/problems/game-play-analysis-iv/) | Medium | core | `retention`, `first-row-per-group`, `date`, `cte` | [S05](theory/S05_window_frames_time.md) |
| [2356. Number of Unique Subjects Taught by Each Teacher](https://leetcode.com/problems/number-of-unique-subjects-taught-by-each-teacher/) | Easy | core | `count-distinct`, `group-by` | [S02](theory/S02_aggregation.md) |
| [1141. User Activity for the Past 30 Days I](https://leetcode.com/problems/user-activity-for-the-past-30-days-i/) | Easy | core | `date`, `distinct`, `group-by` | [S05](theory/S05_window_frames_time.md) |
| [1084. Sales Analysis III](https://leetcode.com/problems/sales-analysis-iii/) | Easy | core | `group-by`, `having`, `date`, `conditional-aggregation` | [S02](theory/S02_aggregation.md) |
| [596. Classes With at Least 5 Students](https://leetcode.com/problems/classes-with-at-least-5-students/) | Easy | core | `group-by`, `having` | [S02](theory/S02_aggregation.md) |
| [1729. Find Followers Count](https://leetcode.com/problems/find-followers-count/) | Easy | core | `group-by`, `count` | [S02](theory/S02_aggregation.md) |
| [619. Biggest Single Number](https://leetcode.com/problems/biggest-single-number/) | Easy | core | `group-by`, `having`, `scalar-subquery`, `null` | [S04](theory/S04_ranking_cte.md) |
| [1045. Customers Who Bought All Products](https://leetcode.com/problems/customers-who-bought-all-products/) | Medium | core | `relational-division`, `count-distinct`, `subquery` | [S04](theory/S04_ranking_cte.md) |
| [1731. The Number of Employees Which Report to Each Employee](https://leetcode.com/problems/the-number-of-employees-which-report-to-each-employee/) | Easy | core | `self-join`, `group-by`, `avg` | [S03](theory/S03_joins.md) |
| [1789. Primary Department for Each Employee](https://leetcode.com/problems/primary-department-for-each-employee/) | Easy | core | `group-by`, `union`, `conditional-aggregation` | [S06](theory/S06_sets_strings_dialects.md) |
| [610. Triangle Judgement](https://leetcode.com/problems/triangle-judgement/) | Easy | core | `case`, `boolean-logic` | [S01](theory/S01_select_null.md) |
| [180. Consecutive Numbers](https://leetcode.com/problems/consecutive-numbers/) | Medium | core | `lag`, `lead`, `gaps-and-islands` | [S05](theory/S05_window_frames_time.md) |
| [1164. Product Price at a Given Date](https://leetcode.com/problems/product-price-at-a-given-date/) | Medium | core | `as-of`, `ranking`, `cte`, `date` | [S05](theory/S05_window_frames_time.md) |
| [1204. Last Person to Fit in the Bus](https://leetcode.com/problems/last-person-to-fit-in-the-bus/) | Medium | core | `window-frame`, `running-total`, `order-by` | [S05](theory/S05_window_frames_time.md) |
| [1907. Count Salary Categories](https://leetcode.com/problems/count-salary-categories/) | Medium | core | `case`, `union`, `conditional-aggregation` | [S06](theory/S06_sets_strings_dialects.md) |
| [1978. Employees Whose Manager Left the Company](https://leetcode.com/problems/employees-whose-manager-left-the-company/) | Easy | core | `anti-join`, `not-exists`, `null` | [S03](theory/S03_joins.md) |
| [626. Exchange Seats](https://leetcode.com/problems/exchange-seats/) | Medium | core | `case`, `lead`, `lag`, `order-by` | [S05](theory/S05_window_frames_time.md) |
| [1341. Movie Rating](https://leetcode.com/problems/movie-rating/) | Medium | core | `group-by`, `union`, `order-by`, `limit` | [S06](theory/S06_sets_strings_dialects.md) |
| [1321. Restaurant Growth](https://leetcode.com/problems/restaurant-growth/) | Medium | core | `window-frame`, `moving-average`, `date`, `cte` | [S05](theory/S05_window_frames_time.md) |
| [602. Friend Requests II: Who Has the Most Friends](https://leetcode.com/problems/friend-requests-ii-who-has-the-most-friends/) | Medium | core | `union-all`, `group-by`, `graph` | [S06](theory/S06_sets_strings_dialects.md) |
| [585. Investments in 2016](https://leetcode.com/problems/investments-in-2016/) | Medium | extension | `window-aggregate`, `duplicates`, `group-by` | [S04](theory/S04_ranking_cte.md) |
| [185. Department Top Three Salaries](https://leetcode.com/problems/department-top-three-salaries/) | Hard | core | `dense-rank`, `top-n-per-group`, `window-function` | [S04](theory/S04_ranking_cte.md) |
| [1667. Fix Names in a Table](https://leetcode.com/problems/fix-names-in-a-table/) | Easy | core | `string`, `case` | [S06](theory/S06_sets_strings_dialects.md) |
| [1527. Patients With a Condition](https://leetcode.com/problems/patients-with-a-condition/) | Easy | core | `string`, `pattern-matching` | [S06](theory/S06_sets_strings_dialects.md) |
| [196. Delete Duplicate Emails](https://leetcode.com/problems/delete-duplicate-emails/) | Easy | extension | `deduplication`, `delete`, `self-join` | [S07](theory/S07_indexes_transactions.md) |
| [176. Second Highest Salary](https://leetcode.com/problems/second-highest-salary/) | Medium | core | `ranking`, `distinct`, `scalar-subquery`, `null` | [S04](theory/S04_ranking_cte.md) |
| [1484. Group Sold Products By The Date](https://leetcode.com/problems/group-sold-products-by-the-date/) | Easy | core | `string-aggregation`, `distinct`, `group-by` | [S06](theory/S06_sets_strings_dialects.md) |
| [1327. List the Products Ordered in a Period](https://leetcode.com/problems/list-the-products-ordered-in-a-period/) | Easy | core | `date`, `group-by`, `having` | [S02](theory/S02_aggregation.md) |
| [1517. Find Users With Valid E-Mails](https://leetcode.com/problems/find-users-with-valid-e-mails/) | Easy | extension | `regex`, `string` | [S06](theory/S06_sets_strings_dialects.md) |
| [175. Combine Two Tables](https://leetcode.com/problems/combine-two-tables/) | Easy | core | `left-join`, `null` | [S03](theory/S03_joins.md) |
| [177. Nth Highest Salary](https://leetcode.com/problems/nth-highest-salary/) | Medium | extension | `dense-rank`, `top-n-per-group`, `scalar-subquery` | [S04](theory/S04_ranking_cte.md) |
| [178. Rank Scores](https://leetcode.com/problems/rank-scores/) | Medium | core | `dense-rank`, `rank`, `row-number`, `window-function` | [S04](theory/S04_ranking_cte.md) |
| [181. Employees Earning More Than Their Managers](https://leetcode.com/problems/employees-earning-more-than-their-managers/) | Easy | core | `self-join` | [S03](theory/S03_joins.md) |
| [182. Duplicate Emails](https://leetcode.com/problems/duplicate-emails/) | Easy | core | `duplicates`, `group-by`, `having` | [S02](theory/S02_aggregation.md) |
| [183. Customers Who Never Order](https://leetcode.com/problems/customers-who-never-order/) | Easy | core | `anti-join`, `not-exists`, `null` | [S03](theory/S03_joins.md) |
| [184. Department Highest Salary](https://leetcode.com/problems/department-highest-salary/) | Medium | core | `top-n-per-group`, `join`, `cte` | [S04](theory/S04_ranking_cte.md) |
| [262. Trips and Users](https://leetcode.com/problems/trips-and-users/) | Hard | stretch | `conditional-aggregation`, `date`, `join` | [S02](theory/S02_aggregation.md) |
| [601. Human Traffic of Stadium](https://leetcode.com/problems/human-traffic-of-stadium/) | Hard | stretch | `gaps-and-islands`, `row-number`, `cte` | [S05](theory/S05_window_frames_time.md) |

[Tags đầy đủ](TAGS.md) · [Nguồn/verification](SOURCES.md) · [Local original exercises](LOCAL_CHALLENGES.md).

