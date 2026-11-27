public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class UnionFind {
        private final int[] parent;
        private final int[] size;

        UnionFind(int count) {
            parent = new int[count];
            size = new int[count];
            for (int i = 0; i < count; i++) {
                parent[i] = i;
                size[i] = 1;
            }
        }

        int find(int value) {
            int root = value;
            while (parent[root] != root) {
                root = parent[root];
            }
            return root;
        }

        boolean union(int left, int right) {
            int rootLeft = find(left);
            int rootRight = find(right);
            if (rootLeft == rootRight) {
                return false;
            }
            if (size[rootLeft] < size[rootRight]) {
                int temp = rootLeft;
                rootLeft = rootRight;
                rootRight = temp;
            }
            parent[rootRight] = rootLeft;
            size[rootLeft] += size[rootRight];
            return true;
        }

        int componentSize(int value) {
            return size[find(value)];
        }
    }

    static int hops(UnionFind sets, int value) {
        int count = 0;
        while (sets.parent[value] != value) {
            value = sets.parent[value];
            count++;
        }
        return count;
    }

    public static void main(String[] args) {
        UnionFind sets = new UnionFind(6);
        for (int i = 0; i < 5; i++) {
            sets.union(i, i + 1);
        }
        require(java.util.Arrays.equals(sets.parent, new int[] {0, 0, 0, 0, 0, 0}), "union by size creates star");
        require(hops(sets, 5) == 1 && sets.find(5) == 0, "one parent jump");
        UnionFind balanced = new UnionFind(8);
        balanced.union(0, 1);
        balanced.union(2, 3);
        balanced.union(4, 5);
        balanced.union(6, 7);
        balanced.union(0, 2);
        balanced.union(4, 6);
        balanced.union(0, 4);
        require(hops(balanced, 7) == 3, "different balanced merge schedule");
        require(balanced.find(7) == 0 && hops(balanced, 7) == 3, "compression actually removed");
        System.out.println("exercise277=OK");
    }
}
