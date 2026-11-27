package probe;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/** One endpoint so a successful run is observable over HTTP. */
@RestController
public class ProbeController {

  @GetMapping("/")
  public String hello() {
    return "PROBE_OK";
  }
}
