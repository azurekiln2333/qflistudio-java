public class Main {
    static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    sealed interface Shape permits Circle, Square, Rect, Triangle {
    }

    record Circle(double radius) implements Shape {
    }

    record Square(double side) implements Shape {
    }

    record Rect(double width, double height) implements Shape {
    }

    record Triangle(double base, double height) implements Shape {
    }

    static String describe(Shape shape) {
        if (shape instanceof Circle circle) {
            return "circle r=" + circle.radius();
        }
        if (shape instanceof Square square) {
            return "square side=" + square.side();
        }
        if (shape instanceof Rect rect) {
            return "rect " + rect.width() + "x" + rect.height();
        }
        if (shape instanceof Triangle triangle) {
            return "triangle " + triangle.base() + "x" + triangle.height();
        }
        throw new IllegalStateException("unreachable");
    }

    public static void main(String[] args) {
        Shape[] shapes = {new Circle(2), new Square(3), new Rect(4, 5), new Triangle(6, 7)};
        for (Shape shape : shapes) {
            System.out.println(describe(shape));
        }
        require(describe(new Triangle(6, 7)).equals("triangle 6.0x7.0"), "triangle dispatch");
        require(Shape.class.getPermittedSubclasses().length == 4, "permits count");
        require(describe(new Circle(2)).equals("circle r=2.0"), "old dispatch");
        System.out.println("sealed=" + Shape.class.isSealed());
        System.out.println("permitted=" + Shape.class.getPermittedSubclasses().length);
    }
}
