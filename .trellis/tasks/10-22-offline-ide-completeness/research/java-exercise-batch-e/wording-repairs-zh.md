# 任务措辞修复

## 153 OptionalInt 最大值

原答案声明 int max。源码已有 OptionalInt max。同一作用域重名无法编译。候选答案把局部变量改名为 maxValue。候选答案仍在原 main 作用域。OptionalInt max 保持可见。本批断言普通、空数组与全负三种情形。

## 154 Optional.or 链

原答案调用 fromMemory。源码只有 fromCache。候选答案改用 fromCache。本批删除伪造别名。链尾 orElse 不会执行。默认值由 or 提供。

## 155 对象数组排序

答案改为页数降序。books[0] 由最小页改为最大页。旧标签 min 不再描述首项。本批把标签改为 first。断言改为首项与并列次序。