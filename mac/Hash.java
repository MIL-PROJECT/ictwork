import java.io.BufferedReader;
import java.io.InputStreamReader;
import org.springframework.security.crypto.bcrypt.BCrypt;

// JDK source-file mode, using the Spring Security jar from the verified WAR.
class Hash {
    public static void main(String[] args) throws Exception {
        String input = new BufferedReader(new InputStreamReader(System.in)).readLine();
        System.out.println(BCrypt.hashpw(input, BCrypt.gensalt(12)));
    }
}
