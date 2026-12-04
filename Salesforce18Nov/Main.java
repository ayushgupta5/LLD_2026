
import lombok.AllArgsConstructor;
import lombok.Data;

import java.util.ArrayList;
import java.util.List;

// Functional Requirements
// 1. Send notifications
// 2. Support Email, Push and SMS
// 3. Multiple users can subscribe
// 4. Users can unsubscribe
// 5. Users can select multiple notification channels


enum NotificationType {
    EMAIL, PUSH, SMS
}
@Data
@AllArgsConstructor
class Notification {
    private int notificationID;
    private String message;
    private NotificationType notificationType;
}

interface Observer {
    void update(String message);
}
@Data
@AllArgsConstructor
class User implements Observer {
    private int userID;
    private String name;
    private String email;
    private String phone;

    @Override
    public void update(String message) {
        System.out.println("Send the message");
    }
}
interface Subject {
    void subscribe(Observer observer);
    void unSubscribe(Observer observer);
    void notify(String message);
}
class NotificationProcessor implements Subject{
    private List<Observer> observerList;
    NotificationProcessor(List<Observer> observerList) {
        this.observerList = observerList;
    }

    @Override
    public void subscribe(Observer observer) {
        observerList.add(observer);
    }

    @Override
    public void unSubscribe(Observer observer) {
        observerList.remove(observer);
    }

    @Override
    public void notify(String message) {
        for(Observer observer: observerList) {
            observer.update(message);
        }
    }
}
// Strategy Pattern
interface NotificationStrategy {
    void sendNotification(String message);
}
class Email implements NotificationStrategy  {
    @Override
    public void sendNotification(String message) {
        System.out.println("Sending Notification Via Email " + message);
    }
}
class SMS implements NotificationStrategy  {
    @Override
    public void sendNotification(String message) {
        System.out.println("Sending Notification Via SMS " + message);
    }
}
class Push implements NotificationStrategy  {
    @Override
    public void sendNotification(String message) {
        System.out.println("Sending Notification Via Push " + message);
    }
}
class NotificationService {
    private NotificationStrategy notificationStrategy;
    NotificationService(NotificationStrategy notificationStrategy) {
        this.notificationStrategy = notificationStrategy;
    }
    void notify(String message) {
        notificationStrategy.sendNotification(message);
    }
}
class Main{
    public static void main(String[] args) {
        User user1=new User(1, "Ayush", "ayush@gmail.com", "111");
        User user2=new User(1, "Aditya", "aditya@gmail.com", "222");


    }
}