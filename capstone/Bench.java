import kr.ictwork.ai.review.ImpactEngine;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
public class Bench {
 public static void main(String[] args) throws Exception {
  var om=new ObjectMapper(); var in=new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
  var engine=new ImpactEngine(12465,args[0]); String line;
  while ((line=in.readLine())!=null) {
    var a=om.readTree(line); String t=a.get("title").asText(), d=a.get("description").asText(), s=a.get("serviceImpact").asText(), v=a.get("v").asText();
    var req=engine.requestBody(t,d,s,v);
    if (a.has("inspect")) System.out.println(req);
    else System.out.println(om.writeValueAsString(engine.analyze(t,d,s,v)));
    System.out.flush();
  }
 }
}