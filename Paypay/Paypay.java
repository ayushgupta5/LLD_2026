import lombok.AllArgsConstructor;
import lombok.Data;

import java.util.ArrayList;
import java.util.List;

// ======================= Strategy Pattern =======================
// Payment method can be swapped at runtime without changing PaymentProcessor.
interface PaymentStrategy {
    void pay(double amount);
}

class UPI implements PaymentStrategy {
    @Override
    public void pay(double amount) {
        System.out.println("Paid Rs." + amount + " using UPI");
    }
}

class NetBanking implements PaymentStrategy {
    @Override
    public void pay(double amount) {
        System.out.println("Paid Rs." + amount + " using NetBanking");
    }
}

class CreditCard implements PaymentStrategy {
    @Override
    public void pay(double amount) {
        System.out.println("Paid Rs." + amount + " using CreditCard");
    }
}

// ======================= Factory Pattern =======================
// Product interface: every notification channel knows how to send a message.
enum NotificationType {
    EMAIL, PUSH, SMS
}

interface NotificationChannel {
    void send(String recipient, String message);
}

class EmailNotification implements NotificationChannel {
    @Override
    public void send(String recipient, String message) {
        System.out.println("   [EMAIL] to " + recipient + " : " + message);
    }
}

class PushNotification implements NotificationChannel {
    @Override
    public void send(String recipient, String message) {
        System.out.println("   [PUSH]  to " + recipient + " : " + message);
    }
}

class SMSNotification implements NotificationChannel {
    @Override
    public void send(String recipient, String message) {
        System.out.println("   [SMS]   to " + recipient + " : " + message);
    }
}

// Factory: the only place that decides which concrete channel to create.
class NotificationFactory {
    public static NotificationChannel create(NotificationType type) {
        switch (type) {
            case EMAIL: return new EmailNotification();
            case PUSH:  return new PushNotification();
            case SMS:   return new SMSNotification();
            default:    throw new IllegalArgumentException("Invalid notification type: " + type);
        }
    }
}

// ======================= Observer Pattern =======================
interface Observer {
    void update(String message);
}

@Data
@AllArgsConstructor
class User implements Observer {
    private int userID;
    private String userName;
    private String userEmail;
    private String userPhone;
    private List<NotificationType> preferredChannels;   // user can pick multiple channels

    @Override
    public void update(String message) {
        System.out.println(" -> Notifying " + userName);
        for (NotificationType type : preferredChannels) {
            NotificationChannel channel = NotificationFactory.create(type);   // Factory used here
            channel.send(recipientFor(type), message);
        }
    }

    private String recipientFor(NotificationType type) {
        switch (type) {
            case EMAIL: return userEmail;
            case SMS:   return userPhone;
            default:    return userName;   // PUSH goes to the user's device
        }
    }
}

interface Subject {
    void subscribe(Observer observer);
    void unSubscribe(Observer observer);
    void notifyObservers(String message);
}

class NotificationProcessor implements Subject {
    private final List<Observer> observerList = new ArrayList<>();

    @Override
    public void subscribe(Observer observer) {
        observerList.add(observer);
    }

    @Override
    public void unSubscribe(Observer observer) {
        observerList.remove(observer);
    }

    @Override
    public void notifyObservers(String message) {
        for (Observer observer : observerList) {
            observer.update(message);
        }
    }
}

// ======================= Context that ties everything together =======================
class PaymentProcessor {
    private PaymentStrategy paymentStrategy;
    private final Subject notificationProcessor;

    PaymentProcessor(PaymentStrategy paymentStrategy, Subject notificationProcessor) {
        this.paymentStrategy = paymentStrategy;
        this.notificationProcessor = notificationProcessor;
    }

    // Strategy can be changed at runtime
    void setPaymentStrategy(PaymentStrategy paymentStrategy) {
        this.paymentStrategy = paymentStrategy;
    }

    void pay(double amount) {
        paymentStrategy.pay(amount);
        notificationProcessor.notifyObservers(
                "Payment of Rs." + amount + " via " + paymentStrategy.getClass().getSimpleName() + " successful");
    }
}

public class Paypay {
    public static void main(String[] args) {
        // Observers (users) with their preferred channels
        User ayush = new User(1, "Ayush", "ayush@gmail.com", "9999999999",
                List.of(NotificationType.EMAIL, NotificationType.SMS));
        User aditya = new User(2, "Aditya", "aditya@gmail.com", "8888888888",
                List.of(NotificationType.PUSH));

        // Subject
        NotificationProcessor notificationProcessor = new NotificationProcessor();
        notificationProcessor.subscribe(ayush);
        notificationProcessor.subscribe(aditya);

        // Strategy: start with UPI
        PaymentProcessor paymentProcessor = new PaymentProcessor(new UPI(), notificationProcessor);
        System.out.println("===== Payment 1 =====");
        paymentProcessor.pay(500);

        // Switch strategy at runtime
        paymentProcessor.setPaymentStrategy(new CreditCard());
        System.out.println("\n===== Payment 2 =====");
        paymentProcessor.pay(1200);

        // Unsubscribe one observer
        notificationProcessor.unSubscribe(aditya);
        paymentProcessor.setPaymentStrategy(new NetBanking());
        System.out.println("\n===== Payment 3 (Aditya unsubscribed) =====");
        paymentProcessor.pay(750);
    }
}
