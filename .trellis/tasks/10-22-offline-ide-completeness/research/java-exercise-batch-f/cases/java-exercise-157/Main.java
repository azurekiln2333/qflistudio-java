public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    static final class DisjointSet {
        private final int[] parent;
        private final int[] rank;
        private int groups;

        DisjointSet(int size) {
            parent = new int[size];
            rank = new int[size];
            groups = size;
            for (int i = 0; i < size; i++) {
                parent[i] = i;
            }
        }

        int find(int node) {
            if (parent[node] != node) {
                parent[node] = find(parent[node]);
            }
            return parent[node];
        }

        boolean union(int left, int right) {
            int a = find(left);
            int b = find(right);
            if (a == b) {
                return false;
            }
            if (rank[a] < rank[b]) {
                parent[a] = b;
            } else if (rank[a] > rank[b]) {
                parent[b] = a;
            } else {
                parent[b] = a;
                rank[a]++;
            }
            groups--;
            return true;
        }

        public int groups() {
            return groups;
        }
    }

    public static void main(String[] args) {
        DisjointSet set = new DisjointSet(6);
        System.out.println("initialGroups=" + set.groups);
        System.out.println("union01=" + set.union(0, 1));
        System.out.println("union12=" + set.union(1, 2));
        System.out.println("union01Again=" + set.union(0, 2));
        System.out.println("union34=" + set.union(3, 4));
        System.out.println("sameRoot=" + (set.find(0) == set.find(2)));
        System.out.println("differentRoot=" + (set.find(0) == set.find(3)));
        System.out.println("groups=" + set.groups);
        require(set.groups() == 3, "exercise157 three successful unions leave three components");
        require(set.groups() == set.groups, "exercise157 the getter agrees with the tracked field");
        int beforeDuplicate = set.groups();
        boolean duplicate = set.union(0, 2);
        require(!duplicate && set.groups() == beforeDuplicate, "exercise157 a repeated union does not decrement the count");
        DisjointSet fresh = new DisjointSet(4);
        require(fresh.groups() == 4, "exercise157 a fresh set starts with one component per node");
        require(set.find(0) == set.find(2), "exercise157 nodes 0 and 2 share one component after the unions");
        require(set.find(0) != set.find(3), "exercise157 nodes 0 and 3 stay in disjoint components");
        require(!(set.find(0) == set.find(3)), "exercise157 the printed differentRoot expression is false");
    }
}