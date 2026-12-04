
import lombok.AllArgsConstructor;
import lombok.Data;

import java.util.ArrayList;
import java.util.List;

// Classes: Message, Topic, Producer, Consumer, Retention

@Data
@AllArgsConstructor
class Message {
    private int messageID;
    private String message;
    private String createdAt;
}

@Data
@AllArgsConstructor
class Producer {
    private int producerID;
    private String producerConfig;
    private String createdAt;
}

@Data
@AllArgsConstructor
class Consumer {
    private int consumerID;
    private String consumerConfig;
    private String createdAt;
}

@Data
@AllArgsConstructor
class Retention {
    private int retentionID;
    private String retentionConfig;
    private int ttlValue;
    private String createdAt;
}


// Functionality: publish(), consume(), saveEventConfig()

interface IPublisher {
    void publish(String message);
}

class Publisher implements IPublisher {

    @Override
    public void publish(String message) {
        System.out.println("Message Publish " + message);
    }
}

interface IConsumer {
    void consume(String message);
}

class Consume implements IConsumer {

    @Override
    public void consume(String message) {
        System.out.println("Consuming the Message " + message);
    }
}

interface ISaveEventConfig {
    void saveEventConfig();
}

class SaveEventConfig implements ISaveEventConfig {

    @Override
    public void saveEventConfig() {
        System.out.println("Saving the Event Config");
    }
}


// Observer Pattern Subscription

interface Observer {
    void update(String message);
}

@Data
@AllArgsConstructor
class Topic implements Observer {

    private int topicID;
    private String topicName;
    private String topicConfig;
    private String createdAt;

    @Override
    public void update(String message) {
        System.out.println("Topic got the Update with this message " + message);
    }
}

interface Subject {
    void subscribe(Observer observer);
    void unSubscribe(Observer observer);
    void notify(String message);
}

class NotificationProcess implements Subject {
    List<Observer> observerList;
    NotificationProcess(List<Observer> observerList) {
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
        for (Observer observer : observerList) {
            observer.update(message);
        }
    }
}


interface ITopicConfig {
    void save();
    void delete();
}

class TopicConfig implements ITopicConfig {
    @Override
    public void save() {
        System.out.println("Save the message with retention policy config");
    }
    @Override
    public void delete() {
        System.out.println("Delete the message if TTL Expires");
    }
}


// Strategy Pattern for RetentionPolicy
// TimeBasedRetentionPolicy
// SizeBasedRetentionPolicy
// CountBasedRetention

interface RetentionPolicyStrategy {
    void saveRetentionPolicy(int time);
}
class TimeBasedRetentionPolicy implements RetentionPolicyStrategy {
    @Override
    public void saveRetentionPolicy(int time) {
        System.out.println("Saving the saveRetentionPolicy as TimeBasedRetentionPolicy");
    }
}
class SizeBasedRetentionPolicy implements RetentionPolicyStrategy {
    @Override
    public void saveRetentionPolicy(int time) {
        System.out.println("Saving the saveRetentionPolicy as SizeBasedRetentionPolicy");
    }
}
class CountBasedRetention implements RetentionPolicyStrategy {
    @Override
    public void saveRetentionPolicy(int time) {
        System.out.println("Saving the saveRetentionPolicy as CountBasedRetention");
    }
}

class RetentionPolicyProcessor {
    private RetentionPolicyStrategy retentionPolicyStrategy;
    RetentionPolicyProcessor(RetentionPolicyStrategy retentionPolicyProcessor) {
        this.retentionPolicyStrategy = retentionPolicyProcessor;
    }
    void saveRetentionPolicy(int timeVal) {
        retentionPolicyStrategy.saveRetentionPolicy(timeVal);
    }
}


// Main class

public class Main {
    public static void main(String[] args) {
        // 1. Producer publishes a message
        IPublisher publisher = new Publisher();
        publisher.publish("Order Created Successfully");

        // 2. Consumer consumes a message
        IConsumer consumer = new Consume();
        consumer.consume("Order Created Successfully");

        // 3. Save Event Configuration
        ISaveEventConfig saveEventConfig = new SaveEventConfig();
        saveEventConfig.saveEventConfig();

        // 4. Observer Pattern - Topic Subscription
        List<Observer> observerList = new ArrayList<>();
        NotificationProcess notificationProcess = new NotificationProcess(observerList);
        Topic topic1 = new Topic(1, "OrderTopic", "Order Configuration", "2026-11-19");
        Topic topic2 = new Topic(2, "PaymentTopic", "Payment Configuration", "2026-11-19");
        notificationProcess.subscribe(topic1);
        notificationProcess.subscribe(topic2);
        notificationProcess.notify("New Order Received");

        // Unsubscribe Topic
        notificationProcess.unSubscribe(topic2);
        notificationProcess.notify("Order Processing");

        // 5. Topic Configuration
        ITopicConfig topicConfig = new TopicConfig();
        topicConfig.save();
        topicConfig.delete();

        // 6. Strategy Pattern - Time Based Retention
        RetentionPolicyProcessor retentionPolicyProcessor = new RetentionPolicyProcessor(new TimeBasedRetentionPolicy());
        retentionPolicyProcessor.saveRetentionPolicy(24);

        // 7. Strategy Pattern - Size Based Retention

        RetentionPolicyProcessor retentionPolicyProcessor1 = new RetentionPolicyProcessor(new SizeBasedRetentionPolicy());
        retentionPolicyProcessor1.saveRetentionPolicy(100);


        // 8. Strategy Pattern - Count Based Retention

        RetentionPolicyProcessor retentionPolicyProcessor2 =
                new RetentionPolicyProcessor(
                        new CountBasedRetention()
                );

        retentionPolicyProcessor2.saveRetentionPolicy(1000);

    }
}
