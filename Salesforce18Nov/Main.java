import lombok.AllArgsConstructor;
import lombok.Data;
import java.util.List;

/*
Functional Requirements
1. send notification
2. Email + Push + SMS
3.
*/
// Strategy Pattern for Sending the Notification
interface NotificationStrategy {
    void sendNotification(String message);
}
class Email implements NotificationStrategy {
    public void sendNotification(String message) {
        System.out.println("Send Notification Via Email " + message);
    }
}
class Push implements NotificationStrategy {
    public void sendNotification(String message) {
        System.out.println("Send Notification Via Push " + message);
    }
}
class SMS implements NotificationStrategy {
    public void sendNotification(String message) {
        System.out.println("Send Notification Via SMS " + message);
    }
}
class NotificationProcessor {
    private NotificationStrategy notificationStrategy;
    NotificationProcessor(NotificationStrategy notificationStrategy) {
        this.notificationStrategy = notificationStrategy;
    }
    void notify(String message) {
        notificationStrategy.sendNotification(message);
    }
}

// Observer Pattern

interface Observer {
    void update(String message);
}
@Data
@AllArgsConstructor
class User implements Observer {
    private int userID;
    private String username;
    private String email;

    @Override
    public void update(String message) {
        System.out.println("Update Notification Via User " + userID + " " + username + " " + email);
    }
}
interface Subject {
    void subscribe(Observer observer);
    void unsubscribe(Observer observer);
    void notify(String message);
}

class NotificationService implements Subject {
    List<Observer> observers;
    NotificationService(List<Observer> observers) {
        this.observers = observers;
    }
    @Override
    public void subscribe(Observer observer) {
        observers.add(observer);
    }

    @Override
    public void unsubscribe(Observer observer) {=
        observers.remove(observer);
    }

    @Override
    public void notify(String message) {
        for (Observer observer : observers) {
            observer.update(message);
        }
    }
}

