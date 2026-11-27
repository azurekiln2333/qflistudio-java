package probe;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.ConfigurableApplicationContext;

/**
 * Minimal Spring Boot probe used to prove the bundled dependency set on the host
 * JVM and, later, to measure startup on the HarmonyOS runtime.
 *
 * The process must stay alive after the embedded server starts so the Dart side
 * can issue an HTTP request and then stop it, mirroring the product's
 * long-running server mode.
 */
@SpringBootApplication
public class ProbeApplication {

  public static void main(String[] args) throws Exception {
    // Port 0 lets the OS choose; the actual port is allocated at bind time.
    SpringApplication application = new SpringApplication(ProbeApplication.class);
    application.setDefaultProperties(java.util.Map.of("server.port", "0"));
    ConfigurableApplicationContext context = application.run(args);
    String port = context.getEnvironment().getProperty("local.server.port");
    System.out.println("PROBE_READY port=" + port);
    System.out.flush();
    // Stay alive until the parent stops the child.
    Thread.currentThread().join();
  }
}
