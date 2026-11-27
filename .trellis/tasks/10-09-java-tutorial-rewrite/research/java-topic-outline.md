# Java 100-topic outline

Generated from `tool/java_content/java_topics.dart` by `tool/java_content/outline.dart`. Each topic has a paired example id (`java-example-NNN`) and tutorial id (`java-tutorial-NNN`).

001. **Java 001：第一个 Java 程序** (beginner) — 从零认识 Java 程序结构：类、main 方法、语句与分号。
    - concepts: 程序结构、main 方法、System.out、编译与运行
    - example: `java-example-001`
002. **Java 002：变量与基本类型** (beginner) — 用 int、double、boolean、char 保存不同类型的数据。
    - concepts: 变量、基本类型、字面量
    - example: `java-example-002`
003. **Java 003：算术与运算符** (beginner) — 掌握 + - * / % 以及整数除法与优先级。
    - concepts: 算术运算符、整数除法、取余、优先级
    - example: `java-example-003`
004. **Java 004：类型转换** (beginner) — 自动提升、强制转换与可能的数据丢失。
    - concepts: 自动类型提升、强制转换、精度丢失
    - example: `java-example-004`
005. **Java 005：字符串基础** (beginner) — String 的创建、拼接、长度与常用方法。
    - concepts: String、不可变、字符串方法
    - example: `java-example-005`
006. **Java 006：条件判断** (beginner) — if / else if / else 处理分支逻辑。
    - concepts: if、else if、比较运算符
    - example: `java-example-006`
007. **Java 007：switch 分支** (beginner) — 用 switch 处理多值选择，含新式箭头语法。
    - concepts: switch、case、箭头语法
    - example: `java-example-007`
008. **Java 008：for 循环** (beginner) — 计数循环与累加求和。
    - concepts: for、循环变量、累加
    - example: `java-example-008`
009. **Java 009：while 与 do-while** (beginner) — 条件循环，以及至少执行一次的 do-while。
    - concepts: while、do-while、循环控制
    - example: `java-example-009`
010. **Java 010：数组** (beginner) — 声明、初始化、遍历与数组长度。
    - concepts: 数组、下标、遍历
    - example: `java-example-010`
011. **Java 011：方法定义与调用** (beginner) — 把逻辑封装成方法，理解参数与返回值。
    - concepts: 方法、参数、return
    - example: `java-example-011`
012. **Java 012：递归** (beginner) — 方法调用自身：阶乘与终止条件。
    - concepts: 递归、终止条件、调用栈
    - example: `java-example-012`
013. **Java 013：可变参数与重载** (beginner) — varargs 接收不定参数，方法重载按签名区分。
    - concepts: 可变参数、方法重载、签名
    - example: `java-example-013`
014. **Java 014：枚举入门** (beginner) — 用 enum 表示一组固定常量并携带字段。
    - concepts: enum、常量、字段
    - example: `java-example-014`
015. **Java 015：综合练习：成绩统计** (beginner) — 把变量、循环、数组、方法组合起来统计成绩。
    - concepts: 综合、循环累加、方法复用
    - example: `java-example-015`
016. **Java 016：类与对象** (intermediate) — 定义类、创建对象、通过字段与方法描述状态和行为。
    - concepts: 类、对象、new、字段、方法
    - example: `java-example-016`
017. **Java 017：构造方法与 this** (intermediate) — 用构造器初始化对象，用 this 区分字段与参数。
    - concepts: 构造方法、this、初始化
    - example: `java-example-017`
018. **Java 018：封装与访问控制** (intermediate) — 用 private 字段 + getter/setter 保护内部状态。
    - concepts: 封装、private、getter、setter
    - example: `java-example-018`
019. **Java 019：继承与 super** (intermediate) — 子类继承父类，用 super 调用父类构造器与方法。
    - concepts: 继承、extends、super、方法覆盖
    - example: `java-example-019`
020. **Java 020：多态与动态绑定** (intermediate) — 父类引用指向子类对象，运行时选择实际实现。
    - concepts: 多态、向上转型、动态绑定
    - example: `java-example-020`
021. **Java 021：抽象类** (intermediate) — 定义不能实例化的抽象基类，强制子类实现抽象方法。
    - concepts: abstract、抽象方法、模板方法
    - example: `java-example-021`
022. **Java 022：接口与默认方法** (intermediate) — 用接口定义能力契约，default 方法提供默认实现。
    - concepts: 接口、implements、default 方法
    - example: `java-example-022`
023. **Java 023：静态成员** (intermediate) — static 字段与方法属于类而非实例；静态计数器示例。
    - concepts: static、类变量、静态方法
    - example: `java-example-023`
024. **Java 024：内部类与匿名类** (intermediate) — 成员内部类、静态嵌套类与匿名类。
    - concepts: 嵌套类、匿名类、作用域
    - example: `java-example-024`
025. **Java 025：record 记录类** (intermediate) — 用 record 声明不可变数据载体，自动生成访问器与 equals。
    - concepts: record、不可变、自动生成方法
    - example: `java-example-025`
026. **Java 026：equals 与 hashCode** (intermediate) — 重写 equals/hashCode 让基于内容的对象可正确比较与查找。
    - concepts: equals、hashCode、契约
    - example: `java-example-026`
027. **Java 027：枚举进阶** (intermediate) — 枚举带抽象方法：用每个常量实现自己的行为。
    - concepts: 枚举、抽象方法、策略
    - example: `java-example-027`
028. **Java 028：接口继承与多接口组合** (intermediate) — 接口可继承接口，一个类可实现多个接口。
    - concepts: 接口继承、多接口、能力组合
    - example: `java-example-028`
029. **Java 029：包装类与自动装箱** (intermediate) — 基本类型与包装类型的转换，以及缓存陷阱。
    - concepts: 包装类、自动装箱、缓存
    - example: `java-example-029`
030. **Java 030：综合练习：简易银行账户** (intermediate) — 把类、封装、枚举、异常组合成一个可运行的小系统。
    - concepts: 综合、封装、枚举、异常
    - example: `java-example-030`
031. **Java 031：StringBuilder 高效拼接** (intermediate) — 循环中拼接字符串应使用 StringBuilder。
    - concepts: StringBuilder、可变字符串、性能
    - example: `java-example-031`
032. **Java 032：正则表达式** (intermediate) — 用 Pattern/Matcher 做匹配、提取与替换。
    - concepts: 正则、Pattern、Matcher、分组
    - example: `java-example-032`
033. **Java 033：BigDecimal 精确计算** (intermediate) — 金额计算用 BigDecimal，避免浮点误差。
    - concepts: BigDecimal、精度、舍入
    - example: `java-example-033`
034. **Java 034：java.time 日期时间** (intermediate) — LocalDate/LocalDateTime 与格式化。
    - concepts: java.time、LocalDate、DateTimeFormatter
    - example: `java-example-034`
035. **Java 035：Optional 处理可能为空** (intermediate) — 用 Optional 表达「可能没有值」，避免 null 判断。
    - concepts: Optional、null 安全、链式
    - example: `java-example-035`
036. **Java 036：List 与 ArrayList** (intermediate) — 有序可重复集合：增删查改与遍历。
    - concepts: List、ArrayList、集合
    - example: `java-example-036`
037. **Java 037：HashSet 去重** (intermediate) — 用 Set 保存不重复元素并做集合运算。
    - concepts: Set、HashSet、去重
    - example: `java-example-037`
038. **Java 038：HashMap 键值映射** (intermediate) — 用 Map 存取键值对与遍历技巧。
    - concepts: Map、HashMap、TreeMap、entrySet
    - example: `java-example-038`
039. **Java 039：Comparable 与 Comparator** (intermediate) — 定义自然排序与自定义排序。
    - concepts: Comparable、Comparator、排序
    - example: `java-example-039`
040. **Java 040：泛型方法** (intermediate) — 用类型参数编写可复用的泛型方法。
    - concepts: 泛型、类型参数、类型安全
    - example: `java-example-040`
041. **Java 041：泛型通配符** (intermediate) — 理解 extends/super 上界下界与 PECS 原则。
    - concepts: 通配符、上界、下界、PECS
    - example: `java-example-041`
042. **Java 042：Arrays 实用方法** (intermediate) — 排序、查找、填充与转字符串。
    - concepts: Arrays、排序、二分查找
    - example: `java-example-042`
043. **Java 043：迭代器与增强 for** (intermediate) — Iterator 的遍历与安全删除。
    - concepts: Iterator、遍历、remove
    - example: `java-example-043`
044. **Java 044：对象数组与 varargs 结合** (intermediate) — 用泛型+可变参数写通用的最大/查找工具。
    - concepts: 泛型、可变参数、比较
    - example: `java-example-044`
045. **Java 045：综合练习：词频统计** (intermediate) — 用 Map 与正则统计一段文本的词频。
    - concepts: 综合、Map、正则、排序
    - example: `java-example-045`
046. **Java 046：受检与非受检异常** (intermediate) — 区分 checked/unchecked 异常并选择处理方式。
    - concepts: 异常、checked、unchecked、throws
    - example: `java-example-046`
047. **Java 047：try/catch/finally 与多捕获** (intermediate) — 多个 catch、finally 清理与异常传播。
    - concepts: try、catch、finally、多捕获
    - example: `java-example-047`
048. **Java 048：try-with-resources** (intermediate) — 自动关闭实现了 AutoCloseable 的资源。
    - concepts: try-with-resources、AutoCloseable、资源管理
    - example: `java-example-048`
049. **Java 049：自定义异常** (intermediate) — 定义业务异常类并携带上下文。
    - concepts: 自定义异常、继承、上下文
    - example: `java-example-049`
050. **Java 050：Files 读写文本** (intermediate) — 用 java.nio Files 读写 UTF-8 文本文件。
    - concepts: Files、java.nio、UTF-8、Path
    - example: `java-example-050`
051. **Java 051：按行读取与写入** (intermediate) — BufferedReader/BufferedWriter 流式处理。
    - concepts: BufferedReader、BufferedWriter、流
    - example: `java-example-051`
052. **Java 052：路径与目录操作** (intermediate) — 用 Path/Files 创建目录、判断类型、列出内容。
    - concepts: Path、目录、Files
    - example: `java-example-052`
053. **Java 053：字节流与字符流** (intermediate) — 区分字节流（二进制）与字符流（文本）。
    - concepts: InputStream、Reader、字节、字符
    - example: `java-example-053`
054. **Java 054：序列化基础** (intermediate) — 用 Java 序列化将对象转为字节再恢复。
    - concepts: Serializable、序列化、往返
    - example: `java-example-054`
055. **Java 055：字符编码与乱码** (intermediate) — 理解编码/解码一致性与乱码成因。
    - concepts: 编码、解码、UTF-8、乱码
    - example: `java-example-055`
056. **Java 056：解析简单文本格式** (intermediate) — 手写一个 key=value 配置解析器。
    - concepts: 解析、Map、字符串处理
    - example: `java-example-056`
057. **Java 057：生成器与 Iterable** (intermediate) — 实现 Iterable/Iterator 让对象可被 for 遍历。
    - concepts: Iterable、Iterator、自定义遍历
    - example: `java-example-057`
058. **Java 058：资源泄漏与关闭顺序** (intermediate) — 多资源嵌套关闭与异常抑制。
    - concepts: 资源、关闭顺序、异常抑制
    - example: `java-example-058`
059. **Java 059：断言与防御式编程** (intermediate) — 用校验提前失败，用 assert 做开发期检查。
    - concepts: 防御式编程、校验、assert
    - example: `java-example-059`
060. **Java 060：综合练习：日志分析器** (intermediate) — 读取多行日志，统计级别并处理异常行。
    - concepts: 综合、IO、异常、统计
    - example: `java-example-060`
061. **Java 061：Lambda 入门** (intermediate) — 用 lambda 简洁地传递行为。
    - concepts: lambda、函数式接口、箭头
    - example: `java-example-061`
062. **Java 062：内置函数式接口** (intermediate) — Function、Predicate、Supplier、Consumer 的用途。
    - concepts: Function、Predicate、Consumer、Supplier
    - example: `java-example-062`
063. **Java 063：方法引用** (intermediate) — 用 :: 进一步简化 lambda。
    - concepts: 方法引用、::、可读性
    - example: `java-example-063`
064. **Java 064：Stream 的 map/filter** (intermediate) — 用流式操作变换与过滤集合。
    - concepts: Stream、map、filter、链式
    - example: `java-example-064`
065. **Java 065：Stream 的 reduce 与聚合** (intermediate) — 用 reduce/count/min/max 做归约。
    - concepts: reduce、聚合、Optional
    - example: `java-example-065`
066. **Java 066：Collectors 分组与统计** (intermediate) — groupingBy/counting/joining 常见收集器。
    - concepts: Collectors、groupingBy、joining
    - example: `java-example-066`
067. **Java 067：Stream 的 flatMap** (intermediate) — 把嵌套集合展平成一维流。
    - concepts: flatMap、展平、嵌套集合
    - example: `java-example-067`
068. **Java 068：Stream 的排序与去重** (intermediate) — sorted/distinct/limit/skip 组合。
    - concepts: sorted、distinct、limit、skip
    - example: `java-example-068`
069. **Java 069：流与副作用** (intermediate) — forEach 与 peek，以及为什么应避免副作用。
    - concepts: forEach、peek、副作用
    - example: `java-example-069`
070. **Java 070：并行流** (intermediate) — parallelStream 提升计算密集任务性能与风险。
    - concepts: 并行流、parallel、线程安全
    - example: `java-example-070`
071. **Java 071：CompletableFuture 异步组合** (intermediate) — 用 thenApply/thenCombine 组合异步结果。
    - concepts: CompletableFuture、异步、thenApply
    - example: `java-example-071`
072. **Java 072：Optional 与 Stream 结合** (intermediate) — 用 findFirst/filter 返回 Optional 并安全处理。
    - concepts: Optional、Stream、findFirst
    - example: `java-example-072`
073. **Java 073：函数式管道综合** (intermediate) — 把 map/filter/sorted/collect 组合成完整数据管道。
    - concepts: 管道、综合、Stream
    - example: `java-example-073`
074. **Java 074：Stream 与 IO 结合** (intermediate) — 用 Files.lines 流式处理文件行。
    - concepts: Files.lines、Stream、IO
    - example: `java-example-074`
075. **Java 075：综合练习：排行榜** (intermediate) — 解析得分记录并生成排名。
    - concepts: 综合、Stream、collect、排序
    - example: `java-example-075`
076. **Java 076：创建线程** (advanced) — 用 Thread 与 Runnable 启动线程。
    - concepts: Thread、Runnable、start
    - example: `java-example-076`
077. **Java 077：竞态条件与 synchronized** (advanced) — 多个线程改共享变量会出错，用锁保护。
    - concepts: 竞态、synchronized、原子性
    - example: `java-example-077`
078. **Java 078：Atomic 原子类** (advanced) — 用 AtomicInteger 做无锁原子计数。
    - concepts: AtomicInteger、CAS、无锁
    - example: `java-example-078`
079. **Java 079：线程池 ExecutorService** (advanced) — 用线程池提交任务并收集结果。
    - concepts: ExecutorService、线程池、Future
    - example: `java-example-079`
080. **Java 080：Callable 与超时** (advanced) — 带返回值和超时的任务。
    - concepts: Callable、超时、Future
    - example: `java-example-080`
081. **Java 081：并发集合** (advanced) — 用 ConcurrentHashMap 安全并发读写。
    - concepts: ConcurrentHashMap、并发集合、分段锁
    - example: `java-example-081`
082. **Java 082：CountDownLatch 协调** (advanced) — 用倒计时门塞等待多个任务完成。
    - concepts: CountDownLatch、同步、等待
    - example: `java-example-082`
083. **Java 083：volatile 可见性** (advanced) — volatile 保证可见性但不保证原子性。
    - concepts: volatile、可见性、内存模型
    - example: `java-example-083`
084. **Java 084：死锁与避免** (advanced) — 锁顺序不当会造成死锁，统一加锁顺序可避免。
    - concepts: 死锁、锁顺序、synchronized
    - example: `java-example-084`
085. **Java 085：综合练习：并发下载模拟** (advanced) — 用线程池并发处理任务并汇总结果。
    - concepts: 综合、线程池、Future
    - example: `java-example-085`
086. **Java 086：单例模式** (advanced) — 用枚举或持有类实现线程安全单例。
    - concepts: 单例、设计模式、线程安全
    - example: `java-example-086`
087. **Java 087：工厂模式** (advanced) — 用工厂方法隐藏对象创建细节。
    - concepts: 工厂、多态、解耦
    - example: `java-example-087`
088. **Java 088：建造者模式** (advanced) — 用链式建造者构造多参对象。
    - concepts: 建造者、链式调用、可读性
    - example: `java-example-088`
089. **Java 089：策略模式** (advanced) — 把可互换算法封装成策略对象。
    - concepts: 策略、多态、可扩展
    - example: `java-example-089`
090. **Java 090：观察者模式** (advanced) — 一对多依赖：状态变化自动通知订阅者。
    - concepts: 观察者、订阅、解耦
    - example: `java-example-090`
091. **Java 091：冒泡排序与二分查找** (advanced) — 手写基础排序与有序数组查找。
    - concepts: 排序、二分查找、复杂度
    - example: `java-example-091`
092. **Java 092：递归与动态规划** (advanced) — 用记忆化把指数级递归降为线性。
    - concepts: 动态规划、记忆化、递归
    - example: `java-example-092`
093. **Java 093：图遍历 DFS/BFS** (advanced) — 用栈/队列实现图搜索。
    - concepts: 图、DFS、BFS、访问标记
    - example: `java-example-093`
094. **Java 094：不可变对象设计** (advanced) — 用 final、防御性拷贝构建不可变类型。
    - concepts: 不可变、final、防御性拷贝
    - example: `java-example-094`
095. **Java 095：密封类型与 instanceof 模式匹配** (advanced) — 用 sealed 限定子类集合，用 instanceof 模式匹配免去强制转换。
    - concepts: sealed、instanceof 模式匹配、permits、类型安全
    - example: `java-example-095`
096. **Java 096：手写 JSON 解析** (advanced) — 不依赖库解析简单 JSON 对象。
    - concepts: 解析、状态机、字符串
    - example: `java-example-096`
097. **Java 097：命令行参数与输入** (advanced) — 读取程序参数并在无参数时给出默认值。
    - concepts: args、参数校验、默认值
    - example: `java-example-097`
098. **Java 098：分层设计：控制台 MVC** (advanced) — 把输入、业务、输出分成三层的小应用。
    - concepts: 分层、MVC、职责分离
    - example: `java-example-098`
099. **Java 099：性能与复杂度基础** (advanced) — 用大 O 衡量算法，避免常见性能陷阱。
    - concepts: 复杂度、大O、性能
    - example: `java-example-099`
100. **Java 100：综合项目：迷你任务清单** (advanced) — 综合运用集合、流、异常与分层完成一个小应用。
    - concepts: 综合、Stream、分层、异常
    - example: `java-example-100`
