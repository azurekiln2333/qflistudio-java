import java.util.ArrayDeque;
import java.util.Deque;
import java.util.LinkedList;

public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class Node {
        final String name;

        Node(String name) {
            this.name = name;
        }
    }

    public static void main(String[] args) {
        Deque<String> queue = new LinkedList<>();
        queue.offerLast("first");
        queue.offerLast("second");
        queue.offerFirst("zero");
        System.out.println("queue=" + queue);
        System.out.println("head=" + queue.peekFirst());
        System.out.println("polled=" + queue.pollFirst());
        System.out.println("remaining=" + queue);
        Deque<Integer> stack = new ArrayDeque<>();
        stack.push(1);
        stack.push(2);
        stack.push(3);
        System.out.println("stack=" + stack);
        System.out.println("popped=" + stack.pop());
        System.out.println("size=" + stack.size());
        Deque<Node> nodes = new LinkedList<>();
        Node first = new Node("first");
        Node second = new Node("second");
        nodes.offerLast(first);
        nodes.offerLast(second);
        Node next = nodes.pollFirst();
        require(next == first, "exercise122 pollFirst returns the identity enqueued first");
        require(nodes.pollFirst() == second, "exercise122 FIFO order keeps second after first");
        require(nodes.pollFirst() == null, "exercise122 an empty queue polls null");
    }
}