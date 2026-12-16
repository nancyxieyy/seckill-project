# 高并发秒杀系统 React + SpringBoot WebService(seckill-project)

这是一个个人练习用的秒杀示例。前后端分离，技术栈是 React 和 Spring Boot。秒杀请求先在 Redis 里预减库存，再通过 RabbitMQ 异步写订单。

## 1. 主要功能与成果 (Key Features & Achievements)

* **前端**: 使用 React 构建页面。页面静态化只写在 `docs/static-page-proposal.md`，当前代码没有做预渲染
* **登录**: 注册和登录使用 JWT
* **秒杀**: Redis 预减库存，RabbitMQ 异步下单
* **数据持久层**: 使用 Spring Data JPA（Hibernate）访问 MySQL
* **防超售机制**: 设计并实现库存预扣减、乐观锁等策略，有效防止商品超卖问题

## 2. 技术栈 (Technology Stack)

2.1 **前端 (Frontend)**
* **React**: 用于构建用户界面的主流 JavaScript 库
* **Axios**: 用于处理前后端之间的 HTTP 网络请求
* **NPM**: Node.js 包管理器

2.2 **后端 (Backend)**
* **Spring Boot**: 主流的 Java 应用开发框架，用于快速构建后端服务
* **Maven**: Java 项目构建与依赖管理工具
* **Spring Data JPA / Hibernate**: 访问 MySQL。项目里没有 MyBatis
* **JWT**: 用于实现用户认证与授权的 JSON Web Token 方案

2.3 **高并发中间件 (Middleware for High Concurrency)**
* **Redis**: 缓存秒杀库存，并用一个集合记录已经抢到的用户。代码里没有分布式锁
* **RabbitMQ**: 异步创建订单。项目里没有 Kafka

2.4 **数据库 (Database)**
* **MySQL**: 关系型数据库，用于核心数据的持久化存储

## 3. 系统架构 (System Architecture)

![System Architecture Diagram](docs/images/architecture.png?v=2)

## 4. 数据库 ER 图 (Database ER Diagram)

![System Architecture Diagram](docs/images/Database_ER_Diagram.png?v=2)

## 5. 性能测试 (Load Test)

以前 README 里的对比表把非 2xx 都算成错误，所以错误率大约是 99.9%。对照当时的 `results_optimized.csv`：10850 次请求里 9 次 HTTP 200，10840 次 HTTP 400，另有 1 次连接异常。仓库里的 `tokens.csv` 只有 9 个不同的 JWT，和这 9 次成功对得上。HTTP 400 是售罄或重复购买，不是接口挂了。旧表、旧截图，以及“吞吐提升 34%”这个结论，这里不再沿用。下面是按当前代码重测的一次结果。

**环境（单机，压测机和应用在一起）：**

* 虚拟机：4 vCPU（Intel Xeon，KVM），15 GiB 内存，Ubuntu 24.04
* MySQL 8.0.46、Redis 7.0.15、RabbitMQ 3.12.1、应用（JDK 21）、JMeter 5.6.3
* `spring.jpa.show-sql=true` 保持开启
* 接口：`POST /api/seckill/do_seckill`，请求体 `{"goodsId":2}`，该商品种子库存是 10
* 200 个线程，1 秒内启动，持续 10 秒。每个线程固定使用一个 JWT，共 200 个用户
* 计划：`seckill-test.jmx`。HTTP 200 算受理；业务码 500101（售罄）和 500102（重复购买）算预期结果，不算错误；其他响应算错误

**这一次的结果**（JMeter 报告里的 statistics；p95、p99 是默认的第 95、99 百分位）：

| 分类 | 请求数 | 占比 | 平均响应 (ms) | p95 (ms) | p99 (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 受理（HTTP 200） | 10 | 0.04% | 90.90 | 119 | 119 |
| 售罄（500101） | 22668 | 99.96% | 80.01 | 128 | 277 |
| 重复购买（500102） | 0 | 0 | — | — | — |
| 其他错误 | 0 | 0 | — | — | — |
| 合计 | 22678 | 100% | 80.02 | 128 | 277 |

合计吞吐 2308.66 请求/秒。受理只有 10 笔，都发生在库存减完之前，所以不单独写成吞吐。

库存一旦减到 0，接口会先返回售罄，不会再到“重复购买”。所以这次 10 秒里没有 500102。库存还够时，同一用户再请求一次会返回 500102；压测前用一个用户确认过。

**超卖核对**（RabbitMQ 队列清空之后）：

| 项 | 结果 |
| :--- | :--- |
| goods 2 初始库存 | 10 |
| `seckill_goods.stock_count` | 0 |
| `seckill_order` 行数 | 10 |
| `order_info` 中 goods_id=2 的行数 | 10 |
| Redis `seckill:stock:2` | 0 |
| Redis 已购用户数 | 10 |
| goods 3 / goods 4 的库存 | 50 / 100，没有变化 |

订单数等于卖出数量，库存没有变成负数。goods 3 和 goods 4 没有被动到。

这是同一台机器上的一次运行，不能当成多机或优化前后的对比。同步写数据库的旧实现已经注释掉，这次没有重跑它。

重跑前需要自行准备 MySQL、Redis、RabbitMQ，并把 goods 2 的库存恢复到 10、清掉它的订单和 Redis 键 `seckill:stock:2`、`seckill:users:2`。否则库存已是 0，请求都会是售罄。

```bash
python3 loadtest/prepare_tokens.py 200 loadtest/tokens.csv
jmeter -n -t seckill-test.jmx -l loadtest/results.jtl
```

原始计数见 `loadtest/results.md`。

## 6. 快速启动 (Quick Start)

请确保你的本地环境已安装以下工具：
* JDK 17+
* Node.js v20+
* Maven 3.8+
* MySQL 8.0+
* Redis

### 6.1 克隆项目

```bash
git clone git@github.com:nancyxieyy/seckill-project.git
cd seckill-project
```

### 6.2 启动后段服务

#### 6.2.1 数据库准备

* 启动你本地的 MySQL 服务
* 连接到 MySQL (`/usr/local/mysql/bin/mysql -u root -p`)
* 创建一个名为 `seckill` 的数据库: `CREATE DATABASE seckill CHARACTER SET utf8mb4`;

#### 6.2.2 修改配置:

* 打开 `backend/src/main/resources/application.properties` 文件

* 修改 `spring.datasource.password` 为你自己的 MySQL 密码

#### 6.2.3 运行后端:

* 打开一个终端，进入 backend 目录。

* 运行命令: `mvn spring-boot:run`

* 服务将启动在: `http://localhost:8080`

### 6.3 启动前端服务

#### 6.3.1 安装依赖:

* 打开另一个新的终端，进入 frontend 目录

* 运行命令: `npm install`

#### 6.3.2 运行前端:

* 在上一个终端继续运行: `npm start`

* 应用将启动在: `http://localhost:3000` (或 3001)

### 6.4 访问应用

* 在浏览器中打开 `http://localhost:3000` (或 3001) 即可看到前端页面

## 7. 项目结构

```bash
seckill-project/
├── backend/      # Spring Boot 后端应用源码
├── frontend/     # React 前端应用源码
├── docs/         # 项目文档与图片（例如架构图）
└── README.md     # 你正在看的这个文件
```
